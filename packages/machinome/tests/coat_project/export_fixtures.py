# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Retain the viewer's coat fixtures; never edit their delivered documents.

Exports `Showroom`, `RunningShowroom` and `ClockedShowroom` of `model.py`
with the ordinary `export_node(widget=False)` into the viewer package's
`tests/fixtures/coat/`, and writes a receipt beside them: each document's
version, payload and SHA-256, each model's SHA-256, and the producer's own
values the viewer's tests compare with: every part's published `color` by
its path of names, and the lamp's shade and cushion published numerically
with the switch off, on and off. Run from `packages/machinome` as
`python -m tests.coat_project.export_fixtures`.
"""
import hashlib
import json
import platform
import sys
from pathlib import Path

from machinome.core.export import export_node
from machinome.core.serializer import serialize_node
from machinome.simulation.enumeration import bind_declared_defaults
from .model import ClockedShowroom, RunningShowroom, Showroom


def looks(entry, path, found):
    """Every node's published `color`, by its path of names."""
    found[path] = entry.get('color')
    for child in entry.get('children', ()):
        looks(child, f'{path}/{child["name"]}', found)
    return found


def lamp_sequence():
    """The shade's and the cushion's looks published numerically with the
    switch off, on and off, on one body."""
    node = Showroom()
    bind_declared_defaults(node)
    shade, cushion = node.lamp.shade, node.lamp.cushion
    sequence = []
    for value in (0, 1, 0):
        node.set_state(switch=value)
        published = looks(serialize_node(node, lambda leaf: leaf.name),
                          'Showroom', {})
        assert node.lamp.shade is shade and node.lamp.cushion is cushion
        sequence.append({'switch': value,
                         'shade': published['Showroom/lamp/shade'],
                         'cushion': published['Showroom/lamp/cushion']})
    return sequence


def main():
    destination = (Path(__file__).resolve().parents[3]
                   / 'machinome-viewer/tests/fixtures/coat')
    destination.mkdir(parents=True, exist_ok=True)
    receipt = {'producer': 'machinome.core.export.export_node(widget=False)',
               'source': 'packages/machinome/tests/coat_project/model.py',
               'documents': {}}
    for name, cls in (('posed', Showroom), ('running', RunningShowroom),
                      ('clocked', ClockedShowroom)):
        node = cls()
        bind_declared_defaults(node)
        result = export_node(node, str(destination / name), widget=False)
        assert result['version'] == 17, (name, result['version'])
        document = destination / name / 'manifest.json'
        receipt['documents'][name] = {
            'version': result['version'],
            'program': 'program' in result,
            'clocked': 'clocked' in result,
            'sha256': hashlib.sha256(document.read_bytes()).hexdigest(),
            'models': {str(p.relative_to(document.parent)):
                       hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted((document.parent / 'models').rglob('*.stl'))},
            'looks': looks(result['root'], result['root']['name'], {}),
        }
    receipt['lamp'] = {'sequence': lamp_sequence()}
    repository = Path(__file__).resolve().parents[4]
    receipt['sources'] = {
        path: hashlib.sha256((repository / path).read_bytes()).hexdigest()
        for path in ('packages/machinome/tests/coat_project/model.py',
                     'packages/machinome/tests/coat_project/export_fixtures.py',
                     'packages/machinome/machinome/material.py',
                     'packages/machinome/machinome/core/serializer.py',
                     'uv.lock')}
    receipt['runtime'] = {'python': sys.version, 'executable': sys.executable,
                          'platform': platform.platform()}
    (destination / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
