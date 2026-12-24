# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Retain the viewer's figure fixture; never edit its delivered document.

Exports `Workshop` of `workshop.py` with the ordinary
`export_node(widget=False)` into the viewer package's
`tests/fixtures/figure/`, and writes beside it `posed.json`, where Python
puts every vertex of every part of the two figures at three states, and
`receipt.json`: the document's version and SHA-256, and that of each file it
names, of the Blender file and of what made them. The Blender file is
written first, by `tests/blend_fixtures.py`, so this needs Blender. Run from
`packages/machinome` as `python -m tests.blend_project.export_fixtures`.
"""

import hashlib
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from machinome.core.export import export_node
from machinome.simulation.enumeration import bind_declared_defaults

from ..blender_support import BLENDER, PROJECT, write_fixtures
from .workshop import Workshop

#: Rest; the arms raised; and both people bowed, with an arm held by its two
#: turns.
STATES = ({'raised': 0, 'bow': 0}, {'raised': 70, 'bow': 0},
          {'raised': 35, 'bow': 30})


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def posed(node):
    """Each part's vertices at each state, by its path below the root, in
    the order of its file, in world coordinates, to a millionth of a
    millimetre."""
    states = []
    for inputs in STATES:
        node.set_state(**inputs)
        world = {f'{figure.name}/{part.name}':
                 part.mesh.vertices.round(6).tolist()
                 for figure in (node.smith, node.apprentice)
                 for part in figure.children}
        states.append({'inputs': inputs, 'world': world})
    return {'states': states}


def main():
    destination = (Path(__file__).resolve().parents[3]
                   / 'machinome-viewer/tests/fixtures/figure')
    shutil.rmtree(destination / 'models', ignore_errors=True)
    destination.mkdir(parents=True, exist_ok=True)
    write_fixtures()
    node = Workshop()
    bind_declared_defaults(node)
    result = export_node(node, str(destination), widget=False)
    (destination / 'posed.json').write_text(json.dumps(posed(node)) + '\n')

    repository = Path(__file__).resolve().parents[4]
    receipt = {
        'producer': 'machinome.core.export.export_node(widget=False)',
        'source': 'packages/machinome/tests/blend_project/workshop.py',
        'document': {
            'version': result['version'],
            'sha256': sha256(destination / 'manifest.json'),
            'models': {str(path.relative_to(destination)): sha256(path)
                       for path in sorted(
                           (destination / 'models').rglob('*'))
                       if path.is_file()}},
        'posed': sha256(destination / 'posed.json'),
        'blend': {'file': 'figure.blend', 'blender': subprocess.run(
                      [BLENDER, '--version'], capture_output=True, text=True,
                      check=True).stdout.splitlines()[0],
                  'sha256': sha256(Path(PROJECT) / 'figure.blend')},
        'sources': {path: sha256(repository / path) for path in (
            'packages/machinome/tests/blend_fixtures.py',
            'packages/machinome/tests/blend_project/figures.py',
            'packages/machinome/tests/blend_project/workshop.py',
            'packages/machinome/tests/blend_project/export_fixtures.py',
            'packages/machinome/machinome/node/figure.py',
            'packages/machinome/machinome/core/serializer.py',
            'packages/machinome-node-blender/machinome/node/blender/'
            '__init__.py',
            'packages/machinome-node-blender/machinome/node/blender/'
            'worker.py',
            'uv.lock')},
        'runtime': {'python': sys.version, 'platform': platform.platform()}}
    (destination / 'receipt.json').write_text(
        json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
