"""Read-only: what materials a .blend holds and how its objects use them."""
import json, sys, collections
import bpy

source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()

WANTED = ('Base Color', 'Metallic', 'Roughness', 'Transmission Weight',
          'Transmission', 'Alpha', 'IOR', 'Coat Weight', 'Emission Strength',
          'Sheen Weight', 'Subsurface Weight', 'Specular IOR Level')

def value(socket):
    v = socket.default_value
    try:
        return [round(float(x), 6) for x in v]
    except TypeError:
        return round(float(v), 6)

def describe(material):
    d = {'name': material.name, 'use_nodes': material.use_nodes,
         'users': material.users,
         'viewport': {'diffuse_color': [round(x, 6) for x in material.diffuse_color],
                      'metallic': round(material.metallic, 6),
                      'roughness': round(material.roughness, 6)},
         'blend_method': getattr(material, 'blend_method', None),
         'surface': None, 'inputs': {}, 'nodes': []}
    if material.use_nodes and material.node_tree:
        tree = material.node_tree
        d['nodes'] = sorted(collections.Counter(n.bl_idname for n in tree.nodes).items())
        output = next((n for n in tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'
                       and n.is_active_output), None)
        if output and output.inputs['Surface'].is_linked:
            shader = output.inputs['Surface'].links[0].from_node
            d['surface'] = shader.bl_idname
            if shader.bl_idname == 'ShaderNodeBsdfPrincipled':
                for socket in shader.inputs:
                    if socket.name in WANTED:
                        d['inputs'][socket.name] = {
                            'value': value(socket),
                            'linked_from': (socket.links[0].from_node.bl_idname
                                            if socket.is_linked else None)}
        d['volume_linked'] = bool(output and output.inputs['Volume'].is_linked)
    return d

objects = []
for obj in sorted(scene.objects, key=lambda o: o.name):
    if obj.type != 'MESH':
        continue
    ev = obj.evaluated_get(depsgraph)
    mesh = ev.to_mesh()
    counts = collections.Counter(p.material_index for p in mesh.polygons)
    ev.to_mesh_clear()
    slots = [(s.material.name if s.material else None, s.link) for s in ev.material_slots]
    objects.append({'name': obj.name, 'renders': not obj.hide_render,
                    'slots': slots,
                    'faces_by_slot': sorted(counts.items()),
                    'object_color': [round(x, 4) for x in obj.color],
                    'color_attributes': [a.name for a in obj.data.color_attributes],
                    'uv_layers': len(obj.data.uv_layers)})

result = {'blender': bpy.app.version_string,
          'materials': [describe(m) for m in sorted(bpy.data.materials, key=lambda m: m.name)],
          'images': [(i.name, i.filepath, i.packed_file is not None) for i in bpy.data.images],
          'objects': objects}
with open(out, 'w') as stream:
    json.dump(result, stream, indent=1)
