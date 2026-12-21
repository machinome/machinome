import json, sys
import bpy, mathutils
out = sys.argv[sys.argv.index('--') + 1]
samples = [(0.0843762, 0.2462013, 0.3712377), (0.366253, 0.552011, 0.603827), (0.045, 0.1, 0.126),
           (0.745404, 0.783538, 0.791298), (0.5, 0.1, 0.05), (0.2, 0.4, 0.8), (2.0, 0.5, 0.0), (0.0, 0.0031308, 1.0)]
grid = [i / 1000 for i in range(1001)]
rows = [list(mathutils.Color(c).from_scene_linear_to_srgb()) for c in samples]
curve = [mathutils.Color((v, v, v)).from_scene_linear_to_srgb()[0] for v in grid]
json.dump({'version': bpy.app.version_string, 'samples': samples, 'srgb': rows, 'grid': curve,
           'display': bpy.context.scene.display_settings.display_device,
           'view': bpy.context.scene.view_settings.view_transform}, open(out, 'w'))
