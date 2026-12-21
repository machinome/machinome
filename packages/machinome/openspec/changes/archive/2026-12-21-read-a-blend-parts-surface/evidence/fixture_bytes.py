# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Export the colour, conditional and materials fixtures and record their
bytes.

Adapted from the last cycle's ``fixture_bytes.py``
(``openspec/changes/archive/2026-12-20-make-a-part-of-a-material/evidence/``),
with ``tests/materials_project`` added. Run from ``packages/machinome`` with
the bench's interpreter:

    python openspec/changes/read-a-blend-parts-surface/evidence/fixture_bytes.py base
    python openspec/changes/read-a-blend-parts-surface/evidence/fixture_bytes.py after

It exports the nine classes ``tests/color_project/export_fixtures.py``
exports, the two ``tests/when_project/export_fixtures.py`` exports and the
three ``tests/materials_project/export_fixtures.py`` exports, through the
same ``export_node(widget=False)``, into
``tests/_build_materials_evidence/c5/<label>/<project>/<name>`` (ignored),
with the build directory there too, and writes ``fixtures-<label>.json``
beside this script: per document its version, the manifest's SHA-256, the
SHA-256 of the manifest with its two machine-local fields neutralised
(every ``mtime``, the source file's modification time, and ``source``, the
checkout's revision and dirtiness), each model file's SHA-256, and whether
the neutral manifest equals the committed fixture's under
``machinome-viewer/tests/fixtures/state-color``, ``conditional`` or
``materials``. Nothing is written outside the ignored build path and this
directory.
"""
import hashlib
import json
import os
import sys
import warnings
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
VIEWER_FIXTURES = PACKAGE.parent / 'machinome-viewer/tests/fixtures'
COLOR_NAMES = ('posed', 'powered', 'clocked', 'running', 'invalid-clocked',
               'relation-property', 'clocked-state', 'publication-safe',
               'publication-unsafe')


def neutral(document_bytes):
    """The manifest with its machine-local fields neutralised, dumped as
    ``export_node`` dumps it."""
    document = json.loads(document_bytes)

    def scrub(value):
        if isinstance(value, dict):
            return {key: (0 if key == 'mtime' else scrub(item))
                    for key, item in value.items() if key != 'source'}
        if isinstance(value, list):
            return [scrub(item) for item in value]
        return value
    return json.dumps(scrub(document), indent=2).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(label):
    destination = PACKAGE / 'tests/_build_materials_evidence/c5' / label
    destination.mkdir(parents=True, exist_ok=True)
    os.environ['SOLID_BUILD_DIR'] = str(destination / '_solid_build')
    sys.path.insert(0, str(PACKAGE))
    from machinome.core.export import export_node
    from machinome.simulation.enumeration import bind_declared_defaults
    from tests.color_project.model import (
        Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
        ClockedStateColor, PublicationChoice)
    from tests.when_project.model import Bench, Lamp
    from tests.materials_project.model import Cabin, RunningCabin, ClockedCabin
    projects = {
        'color_project': ('state-color', dict(zip(COLOR_NAMES, (
            Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
            ClockedStateColor, lambda: PublicationChoice(unsafe=False),
            lambda: PublicationChoice(unsafe=True))))),
        'when_project': ('conditional', {'bench': Bench, 'lamp': Lamp}),
        'materials_project': ('materials', {'posed': Cabin,
                                            'running': RunningCabin,
                                            'clocked': ClockedCabin}),
    }
    record = {'label': label, 'documents': {}}
    for project, (fixtures, classes) in projects.items():
        for name, factory in classes.items():
            folder = destination / project / name
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('default')
                node = factory()
                bind_declared_defaults(node)
                result = export_node(node, str(folder), widget=False)
            manifest = (folder / 'manifest.json').read_bytes()
            committed = (VIEWER_FIXTURES / fixtures / name / 'manifest.json').read_bytes()
            models = {str(path.relative_to(folder)): sha(path.read_bytes())
                      for path in sorted((folder / 'models').rglob('*.stl'))}
            record['documents'][f'{project}/{name}'] = {
                'version': result['version'],
                'sha256': sha(manifest),
                'neutral_sha256': sha(neutral(manifest)),
                'source': json.loads(manifest).get('source'),
                'models': models,
                'committed_neutral_sha256': sha(neutral(committed)),
                'neutral_equal_to_committed': neutral(manifest) == neutral(committed),
                'warnings': sorted({(w.category.__name__, str(w.message)[:200],
                                     os.path.relpath(w.filename, PACKAGE), w.lineno)
                                    for w in caught}),
            }
    out = Path(__file__).with_name(f'fixtures-{label}.json')
    out.write_text(json.dumps(record, indent=2, default=list) + '\n')
    for name, entry in record['documents'].items():
        print(f"{name:32} v{entry['version']} raw={entry['sha256'][:12]} "
              f"neutral={entry['neutral_sha256'][:12]} "
              f"committed-neutral-equal={entry['neutral_equal_to_committed']} "
              f"models={len(entry['models'])} warnings={len(entry['warnings'])}")


if __name__ == '__main__':
    main(sys.argv[1])
