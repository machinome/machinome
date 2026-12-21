import bpy
m = bpy.data.materials.new('x'); m.use_nodes = True
p = m.node_tree.nodes['Principled BSDF']
p.inputs['Base Color'].default_value = (2.0, 0.5, -0.1, 1)
p.inputs['Coat Weight'].default_value = 1.5
print('BRIGHT', list(p.inputs['Base Color'].default_value), p.inputs['Coat Weight'].default_value)
