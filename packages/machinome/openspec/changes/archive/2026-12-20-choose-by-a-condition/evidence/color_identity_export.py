# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Export the nine state-colour fixtures and record their hashes.

Run from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/choose-by-a-condition/evidence/color_identity_export.py base

It exports the nine classes ``tests/color_project/export_fixtures.py``
exports, through the same ``export_node(widget=False)``, into
``tests/_build_color_identity/<label>/<name>`` (ignored), with the build
directory there too, and writes ``color-identity-<label>.json`` beside this
script: per fixture the manifest's SHA-256, the SHA-256 of the manifest with
its two machine-local fields neutralised (every ``mtime``, which is the
source file's modification time, and ``source``, which is the checkout's
revision and dirtiness), each model file's SHA-256, the document version, and
every warning raised with its file and line. It compares each with the
committed fixture under ``machinome-viewer/tests/fixtures/state-color`` and
its ``receipt.json``, and records the comparison. Nothing is written outside
the ignored build path and this directory.
"""
import hashlib
import json
import os
import sys
import warnings
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
FIXTURES = PACKAGE.parent / 'machinome-viewer/tests/fixtures/state-color'
NAMES = ('posed', 'powered', 'clocked', 'running', 'invalid-clocked',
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
    destination = PACKAGE / 'tests/_build_color_identity' / label
    destination.mkdir(parents=True, exist_ok=True)
    os.environ['SOLID_BUILD_DIR'] = str(destination / '_solid_build')
    sys.path.insert(0, str(PACKAGE))
    from machinome.core.export import export_node
    from machinome.simulation.enumeration import bind_declared_defaults
    from tests.color_project.model import (
        Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
        ClockedStateColor, PublicationChoice)
    classes = dict(zip(NAMES, (
        Posed, Powered, Clocked, Running, InvalidClocked, PropertyPosed,
        ClockedStateColor, lambda: PublicationChoice(unsafe=False),
        lambda: PublicationChoice(unsafe=True))))
    receipt = json.loads((FIXTURES / 'receipt.json').read_text())
    record = {'label': label, 'documents': {}}
    for name in NAMES:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('default')
            node = classes[name]()
            bind_declared_defaults(node)
            result = export_node(node, str(destination / name), widget=False)
        manifest = (destination / name / 'manifest.json').read_bytes()
        committed = (FIXTURES / name / 'manifest.json').read_bytes()
        models = {str(path.relative_to(destination / name)): sha(path.read_bytes())
                  for path in sorted((destination / name / 'models').rglob('*.stl'))}
        record['documents'][name] = {
            'version': result['version'],
            'sha256': sha(manifest),
            'neutral_sha256': sha(neutral(manifest)),
            'models': models,
            'warnings': sorted({(w.category.__name__, str(w.message),
                                 os.path.relpath(w.filename, PACKAGE), w.lineno)
                                for w in caught}),
            'receipt_sha256': receipt['documents'][name]['sha256'],
            'committed_sha256': sha(committed),
            'committed_neutral_sha256': sha(neutral(committed)),
            'equal_to_receipt': sha(manifest) == receipt['documents'][name]['sha256'],
            'neutral_equal_to_committed': neutral(manifest) == neutral(committed),
            'models_equal_to_receipt': models == receipt['documents'][name]['models'],
        }
    out = Path(__file__).with_name(f'color-identity-{label}.json')
    out.write_text(json.dumps(record, indent=2, default=list) + '\n')
    for name, entry in record['documents'].items():
        print(f"{name:20} v{entry['version']} raw={entry['sha256'][:12]} "
              f"neutral={entry['neutral_sha256'][:12]} "
              f"receipt-raw-equal={entry['equal_to_receipt']} "
              f"committed-neutral-equal={entry['neutral_equal_to_committed']} "
              f"models-equal={entry['models_equal_to_receipt']} "
              f"warnings={len(entry['warnings'])}")


if __name__ == '__main__':
    main(sys.argv[1])
