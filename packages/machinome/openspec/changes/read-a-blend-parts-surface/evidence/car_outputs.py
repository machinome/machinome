"""Read-only: each material's outputs and which one EEVEE and Cycles take."""
import json, sys
import bpy
source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
result = {}
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    e = {'use_nodes': m.use_nodes, 'tree': m.node_tree is not None}
    if m.node_tree is not None:
        t = m.node_tree
        e['outputs'] = [(n.name, n.target, n.is_active_output) for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial']
        for target in ('EEVEE', 'CYCLES'):
            n = t.get_output_node(target)
            e[target] = None if n is None else n.name
        e['reroutes'] = sum(1 for n in t.nodes if n.bl_idname == 'NodeReroute')
        e['muted'] = [n.name for n in t.nodes if n.mute] + [f'link:{l.from_node.name}' for l in t.links if l.is_muted]
    result[m.name] = e
json.dump(result, open(out, 'w'), indent=1)
