"""Throwaway, run on the bench at 2f426ae3 from `packages/machinome` with the
bench's interpreter and PYTHONDONTWRITEBYTECODE=1: does declaring a
`source_recipe` on `BlenderNode` move any artifact name, or only the digest
and the fingerprint? It constructs `Wing` (tests/blend_project/parts.py)
without and then with a recipe, and serializes it with the builder's model
reference (`os.path.relpath(stl_file, build_dir)`). Nothing is built and no
Blender runs. Output: recipe_names.json, each fact [without, with, equal]."""
import json, os, sys
import machinome.node.base
PACKAGE = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(machinome.node.base.__file__))))
TESTS = os.path.join(PACKAGE, 'tests')
sys.path.insert(0, TESTS)
os.environ['SOLID_BUILD_DIR'] = os.path.join(
    TESTS, '_build_materials_evidence', 'c5-revise', 'build')
from machinome.core.serializer import serialize_node
from machinome.node.blender import BlenderNode
from blend_project.parts import Wing


def facts():
    node = Wing()
    build = os.environ['SOLID_BUILD_DIR']
    doc = serialize_node(node, lambda n: os.path.relpath(n.stl_file, build))
    return {'uniq_id': node.uniq_id, 'basepath': node.basepath,
            'stl_file': node.stl_file, 'local_stl': node.local_stl,
            'model': doc['model'], 'digest': node.source_digest,
            'fingerprint': node.source_fingerprint}


before = facts()
BlenderNode.source_recipe = 'mesh and surface, 1'
after = facts()
print(json.dumps({k: [before[k], after[k], before[k] == after[k]]
                  for k in before}, indent=1))
