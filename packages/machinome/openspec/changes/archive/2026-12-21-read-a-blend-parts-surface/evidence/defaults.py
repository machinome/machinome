"""Probe: Principled BSDF inputs and defaults in this Blender, three ways."""
import json, sys
import bpy

out = sys.argv[sys.argv.index('--') + 1]

def value(socket):
    if not hasattr(socket, 'default_value'):
        return None
    v = socket.default_value
    try:
        return [float(x) for x in v]
    except TypeError:
        return float(v)

def describe(node):
    return [{'name': s.name, 'identifier': s.identifier, 'type': s.type,
             'enabled': s.enabled, 'hide_value': s.hide_value,
             'value': value(s)} for s in node.inputs]

group = bpy.data.node_groups.new('probe', 'ShaderNodeTree')
fresh = group.nodes.new('ShaderNodeBsdfPrincipled')
material = bpy.data.materials.new('probe')
material.use_nodes = True
default_tree = next(n for n in material.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
rna = bpy.types.Material.bl_rna.properties
tree_rna = bpy.types.ShaderNodeTree.bl_rna.functions.keys()
out_rna = bpy.types.ShaderNodeOutputMaterial.bl_rna.properties['target']
result = {
    'blender': bpy.app.version_string,
    'fresh_node': describe(fresh),
    'material_default_tree': describe(default_tree),
    'differ': [a['name'] for a, b in zip(describe(fresh), describe(default_tree)) if a['value'] != b['value']],
    'fresh_properties': {'distribution': fresh.distribution, 'subsurface_method': fresh.subsurface_method},
    'material_new_viewport': {'diffuse_color': list(material.diffuse_color), 'metallic': material.metallic, 'roughness': material.roughness},
    'diffuse_color_subtype': rna['diffuse_color'].subtype,
    'tree_functions': tree_rna,
    'output_targets': [i.identifier for i in out_rna.enum_items],
}
with open(out, 'w') as f:
    json.dump(result, f, indent=1)
