import json, sys, collections
import bpy
source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
dg = bpy.context.evaluated_depsgraph_get()
rows = {}
for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if obj.type != 'MESH' or obj.hide_render:
        continue
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    slots = len(ev.material_slots)
    counts = collections.Counter(p.material_index for p in mesh.polygons)
    ev.to_mesh_clear()
    past = {k: v for k, v in counts.items() if k >= slots}
    if past:
        rows[obj.name] = {'slots': slots, 'past': sorted(past.items()), 'modifiers': [m.type for m in obj.modifiers]}
json.dump(rows, open(out, 'w'), indent=1)
