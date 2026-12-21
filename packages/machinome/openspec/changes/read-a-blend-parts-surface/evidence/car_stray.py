import json, sys
import bpy
source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
deps = bpy.context.evaluated_depsgraph_get()
rows = []
for ob in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if ob.type != 'MESH': continue
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh(); raw = sorted({p.material_index for p in me.polygons}); ev.to_mesh_clear()
    me0 = ob.data; raw0 = sorted({p.material_index for p in me0.polygons})
    n = len(ev.material_slots)
    if any(i >= n for i in raw) or any(i >= len(ob.material_slots) for i in raw0):
        rows.append([ob.name, not ob.hide_render, n, raw, len(ob.material_slots), raw0])
json.dump(rows, open(out, 'w'), indent=1)
