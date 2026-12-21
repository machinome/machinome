"""Probe: which material Blender draws a face with; slots and their links."""
import json, os, sys
import bpy, bmesh

out_dir = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 4
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w'); world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
scene.world = world
cam_data = bpy.data.cameras.new('cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 1.0
cam = bpy.data.objects.new('cam', cam_data); cam.location = (0, 0, 5)
scene.collection.objects.link(cam); scene.camera = cam

def emission(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nodes = m.node_tree.nodes; nodes.clear()
    e = nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*rgb, 1)
    o = nodes.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(e.outputs[0], o.inputs['Surface'])
    m.diffuse_color = (*rgb, 1)
    return m

RED, GREEN, BLUE = emission('red', (1, 0, 0)), emission('green', (0, 1, 0)), emission('blue', (0, 0, 1))

def plane(name, size=2.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    return ob

cases = {}
def case(name, build):
    ob = build()
    cases[name] = ob

def o1():
    ob = plane('one_slot_index_3'); ob.data.materials.append(RED)
    for p in ob.data.polygons: p.material_index = 3
    return ob
def o2():
    ob = plane('two_slots_index_5'); ob.data.materials.append(RED); ob.data.materials.append(GREEN)
    for p in ob.data.polygons: p.material_index = 5
    return ob
def o3():
    ob = plane('empty_slot_used'); ob.data.materials.append(None); ob.data.materials.append(GREEN)
    for p in ob.data.polygons: p.material_index = 0
    return ob
def o4():
    ob = plane('object_link'); ob.data.materials.append(RED)
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = GREEN
    return ob
def o6():
    ob = plane('no_slots')
    return ob
for f in (o1, o2, o3, o4, o6):
    case(f.__name__, f)

# Boolean with transferred materials.
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0)); cube = bpy.context.active_object; cube.name = 'bool_cube'
cube.data.materials.append(RED)
bpy.ops.mesh.primitive_cube_add(size=0.6, location=(0.4, 0.4, 0.4)); cutter = bpy.context.active_object; cutter.name = 'cutter'
cutter.data.materials.append(BLUE); cutter.hide_render = True
mod = cube.modifiers.new('b', 'BOOLEAN'); mod.object = cutter; mod.operation = 'DIFFERENCE'
mod.solver = 'EXACT'; mod.material_mode = 'TRANSFER'
cases['bool'] = cube

depsgraph = bpy.context.evaluated_depsgraph_get()
result = {}
for key, ob in cases.items():
    ev = ob.evaluated_get(depsgraph)
    mesh = ev.to_mesh()
    indices = sorted({p.material_index for p in mesh.polygons})
    eval_mesh_materials = [m.name if m else None for m in mesh.materials]
    ev.to_mesh_clear()
    result[key] = {
        'object': ob.name,
        'slots': [(s.material.name if s.material else None, s.link) for s in ob.material_slots],
        'evaluated_slots': [(s.material.name if s.material else None, s.link) for s in ev.material_slots],
        'evaluated_active_material': ev.active_material.name if ev.active_material else None,
        'eval_mesh_materials': eval_mesh_materials,
        'face_indices': indices,
    }

# Render each plane alone, from above.
for key, ob in cases.items():
    if key == 'bool':
        continue
    for other in cases.values():
        other.hide_render = other is not ob
    path = os.path.join(out_dir, f'render_{key}.png')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path)
    px = list(image.pixels[:4])
    result[key]['render_rgba_pixel'] = [round(x, 3) for x in px]

with open(os.path.join(out_dir, 'slots.json'), 'w') as f:
    json.dump(result, f, indent=1)
