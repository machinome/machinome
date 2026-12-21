"""Read-only: how many material slots each rendered mesh object of the car's
master has as Blender evaluates it, and what they hold."""
import collections, json, sys
import bpy
source, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=source)
deps = bpy.context.evaluated_depsgraph_get()
rows = {}
for ob in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if ob.type != 'MESH' or ob.hide_render:
        continue
    ev = ob.evaluated_get(deps)
    rows[ob.name] = [s.material.name if s.material else None
                     for s in ev.material_slots]
json.dump({'version': bpy.app.version_string, 'objects': rows,
           'by_slot_count': collections.Counter(len(v) for v in rows.values()),
           'distinct_per_object': collections.Counter(
               len(set(v)) for v in rows.values())}, open(out, 'w'), indent=1)
