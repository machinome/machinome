"""Read-only: which Principled BSDF inputs each material sets away from a
fresh node's defaults, and which are linked; per-object materials used."""
import json, sys
import bpy
source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
group = bpy.data.node_groups.new('probe', 'ShaderNodeTree')
fresh = group.nodes.new('ShaderNodeBsdfPrincipled')
def val(s):
    v = s.default_value
    try: return tuple(float(x) for x in v)
    except TypeError: return float(v)
defaults = {s.name: val(s) for s in fresh.inputs if hasattr(s, 'default_value')}
result = {'materials': {}, 'objects': {}}
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    e = {}
    if m.use_nodes and m.node_tree:
        o = m.node_tree.get_output_node('EEVEE')
        p = o.inputs['Surface'].links[0].from_node
        e['shader'] = p.bl_idname
        e['properties'] = {'distribution': p.distribution, 'subsurface_method': p.subsurface_method}
        e['away'] = {s.name: val(s) for s in p.inputs if hasattr(s, 'default_value') and val(s) != defaults[s.name]}
        e['linked'] = [s.name for s in p.inputs if s.is_linked]
    else:
        e['display'] = [list(m.diffuse_color), m.metallic, m.roughness]
    result['materials'][m.name] = e
deps = bpy.context.evaluated_depsgraph_get()
stray = 0
for ob in bpy.context.scene.objects:
    if ob.type != 'MESH' or ob.hide_render: continue
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    n = len(ev.material_slots)
    used = sorted({min(p.material_index, n - 1) if n else -1 for p in me.polygons})
    raw = sorted({p.material_index for p in me.polygons})
    ev.to_mesh_clear()
    if raw != used: stray += 1
    result['objects'][ob.name] = [ev.material_slots[i].material.name if ev.material_slots[i].material else None for i in used if i >= 0]
result['stray_objects'] = stray
json.dump(result, open(out, 'w'), indent=1)
