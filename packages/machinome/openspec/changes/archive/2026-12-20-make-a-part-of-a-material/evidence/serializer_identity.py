# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Publish one catalogue model's tree twice in one interpreter, with this
change's `color` serialization and with the one it replaced, and compare.

Run from ``packages/machinome`` with the bench's interpreter:

    python openspec/changes/make-a-part-of-a-material/evidence/serializer_identity.py \
        engines-reconstruction pobeda_car

Written because the car's repository was being edited by someone else
while this change was measured, so a body published now cannot be
compared with the base's body of 2.2: this compares the two
serializations on the same source, at the same moment. The model is
loaded as `catalogue_bodies.py` loads it, in a child interpreter whose
working directory is the repository, writing no bytecode, with
`SOLID_BUILD_DIR` and `TMPDIR` under the bench's ignored
`tests/_build_materials_evidence/identity/`. Inside one symbolic document
the tree is serialized with `serialize_node` as it now is, then again with
`_serialize_color` replaced by the function it was before this change
(`e9edff39`: a `_ColorChoice` as `{when, on, off}`, anything else as
written), each with plain-text and with graph values; the two texts and
the two `document_version`s are compared. Nothing is written into the
project. Prints one line of JSON.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[4]
PYTHON = PACKAGE.parents[1] / '.venv/bin/python'
CATALOGUE = Path('/home/asa/devel/machinome/projects')

CHILD = r'''
import json, sys, warnings
warnings.simplefilter('ignore')
name = sys.argv[1]
from machinome.core import loader
from machinome.core import serializer
from machinome.expression_graph import GraphValue
reference = loader.select_model(name).reference
with loader.project_source_generation(reference) as generation:
    node = loader.load_node(reference, generation=generation)
    program, _ = serializer.compiled_program(node)
    clocked, _ = serializer.compiled_clocked(node)

    def before(node, graph_values):
        from machinome.color import _ColorChoice
        value = node.color
        if isinstance(value, _ColorChoice):
            condition = (value.condition if graph_values
                         else str(GraphValue(value.condition)))
            return {'when': condition, 'on': value.on, 'off': value.off}
        return value

    def written(value):
        # A Layer is published by its key; a graph value by its text.
        key = getattr(value, 'key', None)
        return key if isinstance(key, str) else str(GraphValue(value))

    def text(root):
        return json.dumps(root, indent=2, default=written)

    def nodes(root, found):
        found.append(root)
        for child in root.get('children', ()):
            nodes(child, found)
        return found

    result = {'model': name}
    with serializer.symbolic_document(node):
        for graph in (False, True):
            now = serializer.serialize_node(node, lambda leaf: leaf.name,
                                            graph_values=graph)
            replaced = serializer._serialize_color
            serializer._serialize_color = before
            try:
                then = serializer.serialize_node(node, lambda leaf: leaf.name,
                                                 graph_values=graph)
            finally:
                serializer._serialize_color = replaced
            key = 'graph' if graph else 'text'
            result[key + '_equal'] = text(now) == text(then)
            result[key + '_nodes'] = len(nodes(now, []))
            result[key + '_colours'] = sum(
                entry['color'] is not None for entry in nodes(now, []))
            result[key + '_version_now'] = serializer.document_version(
                now, program=program, clocked=clocked)
            result[key + '_version_then'] = serializer.document_version(
                then, program=program, clocked=clocked)
print(json.dumps(result))
'''


def main(repository, model):
    work = PACKAGE / 'tests/_build_materials_evidence/identity'
    (work / 'tmp').mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               SOLID_BUILD_DIR=str(work / 'build'), TMPDIR=str(work / 'tmp'))
    done = subprocess.run([str(PYTHON), '-c', CHILD, model],
                          cwd=CATALOGUE / repository, env=env,
                          capture_output=True, text=True, timeout=15 * 60)
    lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
    if done.returncode != 0 or not lines:
        print(done.stderr[-3000:])
        sys.exit(1)
    print(lines[-1])


if __name__ == '__main__':
    main(*sys.argv[1:3])
