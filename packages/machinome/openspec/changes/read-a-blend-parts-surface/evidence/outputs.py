"""Probe: which output node Blender takes, and what muting and reroutes do."""
import json, os, sys
import bpy, bmesh

out_dir = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1; scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 4
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w'); world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
scene.world = world
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 1.0
cam = bpy.data.objects.new('cam', cam_data); cam.location = (0, 0, 5)
scene.collection.objects.link(cam); scene.camera = cam

def glowing(name):
    """A material whose Principled BSDF glows red, so a render shows it."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    p = nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    p.inputs['Emission Color'].default_value = (1, 0, 0, 1)
    p.inputs['Emission Strength'].default_value = 1.0
    return m, p, nodes['Material Output']

cases = {}
m, p, o = glowing('plain'); cases['plain'] = m
m, p, o = glowing('two_outputs'); o.target = 'CYCLES'
o2 = m.node_tree.nodes.new('ShaderNodeOutputMaterial'); o2.target = 'EEVEE'
e = m.node_tree.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0, 1, 0, 1)
m.node_tree.links.new(e.outputs[0], o2.inputs['Surface']); cases['two_outputs'] = m
m, p, o = glowing('cycles_only'); o.target = 'CYCLES'; cases['cycles_only'] = m
m, p, o = glowing('muted_link'); m.node_tree.links[0].is_muted = True; cases['muted_link'] = m
m, p, o = glowing('muted_node'); p.mute = True; cases['muted_node'] = m
m, p, o = glowing('reroute')
r = m.node_tree.nodes.new('NodeReroute')
for l in list(m.node_tree.links): m.node_tree.links.remove(l)
m.node_tree.links.new(p.outputs[0], r.inputs[0]); m.node_tree.links.new(r.outputs[0], o.inputs['Surface'])
cases['reroute'] = m
m = bpy.data.materials.new('no_nodes'); m.use_nodes = False; m.diffuse_color = (1, 0, 0, 1); cases['no_nodes'] = m
m = bpy.data.materials.new('never_noded'); cases['never_noded'] = m

result = {}
for name, m in cases.items():
    tree = m.node_tree
    entry = {'use_nodes': m.use_nodes, 'has_tree': tree is not None}
    if tree is not None:
        for target in ('ALL', 'EEVEE', 'CYCLES'):
            node = tree.get_output_node(target)
            entry[f'output_{target}'] = None if node is None else [node.name, node.target, node.is_active_output]
        node = tree.get_output_node('EEVEE')
        if node is not None:
            s = node.inputs['Surface']
            entry['surface_is_linked'] = s.is_linked
            entry['surface_links'] = [(l.from_node.bl_idname, l.is_muted, l.is_valid) for l in s.links]
    # render
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); me.materials.append(m)
    for other in scene.objects:
        if other.type == 'MESH': other.hide_render = other is not ob
    path = os.path.join(out_dir, f'out_{name}.png'); scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    entry['cycles_pixel'] = [round(x, 3) for x in bpy.data.images.load(path).pixels[:4]]
    result[name] = entry
with open(os.path.join(out_dir, 'outputs.json'), 'w') as f:
    json.dump(result, f, indent=1)
