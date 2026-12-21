"""Read-only: the car's Blender parts and the Python colour each is given.

Run with cwd = the engines-reconstruction repository, PYTHONDONTWRITEBYTECODE=1,
SOLID_BUILD_DIR and TMPDIR under the bench's evidence directory. Loads the
model and serializes its body without building geometry; builds nothing."""
import collections, json, os, sys, warnings
warnings.simplefilter('ignore')
from machinome.core import loader
from machinome.core.builder import get_build_dir
from machinome.core.serializer import serialize_node, symbolic_document
from machinome.node.blender import BlenderNode
reference = loader.select_model('pobeda_car').reference
seen = {}
def own_colour(n):
    if 'color' in vars(n):
        return 'instance: ' + repr(vars(n)['color'])
    holder = next((k for k in type(n).__mro__ if 'color' in vars(k)), None)
    value = vars(holder)['color'] if holder is not None else None
    if value is not None:
        return f'class {holder.__name__}: ' + ('property' if hasattr(value, '__get__') else repr(value))
    if getattr(type(n), '_declared_surface', None) is not None:
        return 'declared surface'
    return None
with loader.project_source_generation(reference) as generation:
    node = loader.load_node(reference, generation=generation)
    build_dir = get_build_dir()
    def path_of(rigid):
        p = os.path.relpath(rigid.stl_file, build_dir)
        if isinstance(rigid, BlenderNode):
            seen[p] = {'class': type(rigid).__name__, 'object': rigid.blend_object, 'own': own_colour(rigid)}
        return p
    with symbolic_document(node):
        root = serialize_node(node, path_of, graph_values=True)
instances = []
def walk(entry, inherited):
    colour = entry.get('color')
    if entry.get('model') in seen:
        row = dict(seen[entry['model']]); row['published'] = repr(colour); row['inherited'] = None if inherited is None else repr(inherited)
        instances.append(row)
    for child in entry.get('children', ()):
        walk(child, colour if colour is not None else inherited)
walk(root, None)
summary = collections.Counter('own' if r['own'] else ('inherited' if r['inherited'] is not None else 'none') for r in instances)
kinds = collections.Counter((r['own'] or '-').split(':')[0] for r in instances)
json.dump({'distinct_models': len(seen), 'instances': instances, 'summary': summary, 'kinds': kinds}, open(sys.argv[1], 'w'), indent=1)
print('models', len(seen), 'instances', len(instances), dict(summary), dict(kinds))
print([r for r in instances if not r['own']][:20])
