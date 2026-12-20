# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Retain the viewer's conditional fixtures; never edit their delivered documents.

Exports `Bench` and `Lamp` of `model.py` with the ordinary
`export_node(widget=False)` into the viewer package's
`tests/fixtures/conditional/`, and writes a receipt beside them: each
document's and model's SHA-256, and the producer's own values the viewer's
browser test compares with: the bench's bank, admitted travel and stops over
the request script `tests/test_when_engines.py` runs, from the framework's
`Sim`, and the lamp's two colours. Run from `packages/machinome` as
`python -m tests.when_project.export_fixtures`.
"""
import hashlib
import json
import platform
import sys
from pathlib import Path

from machinome.core.export import export_node
from machinome.simulation.enumeration import bind_declared_defaults
from .model import Bench, Lamp, DARK, LIT, TRAVEL
from ..test_when_engines import SEAT_SCRIPT, seat_record


def main():
    destination = (Path(__file__).resolve().parents[3]
                   / 'machinome-viewer/tests/fixtures/conditional')
    destination.mkdir(parents=True, exist_ok=True)
    receipt = {'producer': 'machinome.core.export.export_node(widget=False)',
               'source': 'packages/machinome/tests/when_project/model.py',
               'documents': {}}
    for name, cls in (('bench', Bench), ('lamp', Lamp)):
        node = cls()
        bind_declared_defaults(node)
        result = export_node(node, str(destination / name), widget=False)
        assert result['version'] == 15, (name, result['version'])
        document = destination / name / 'manifest.json'
        receipt['documents'][name] = {
            'version': result['version'],
            'clocked_identity': result.get('clocked', {}).get('identity'),
            'program': 'program' in result,
            'sha256': hashlib.sha256(document.read_bytes()).hexdigest(),
            'models': {str(p.relative_to(document.parent)):
                       hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted((document.parent / 'models').rglob('*.stl'))}}
    # The producer's values, from the framework's own engine.
    receipt['bench'] = {
        'travel': TRAVEL,
        'script': [{'input': input_id, **request} for input_id, request in SEAT_SCRIPT],
        'requests': seat_record(Bench)}
    receipt['lamp'] = {'off': DARK, 'on': LIT, 'sequence': [DARK, LIT, DARK]}
    repository = Path(__file__).resolve().parents[4]
    receipt['sources'] = {
        path: hashlib.sha256((repository / path).read_bytes()).hexdigest()
        for path in ('packages/machinome/tests/when_project/model.py',
                     'packages/machinome/tests/when_project/export_fixtures.py',
                     'packages/machinome/tests/test_when_engines.py',
                     'packages/machinome/machinome/math.py',
                     'packages/machinome/machinome/core/serializer.py',
                     'uv.lock')}
    receipt['runtime'] = {'python': sys.version, 'executable': sys.executable,
                          'platform': platform.platform()}
    (destination / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
