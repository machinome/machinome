import bpy
g = bpy.data.node_groups.new('g', 'ShaderNodeTree')
for t in ('ShaderNodeBsdfPrincipled', 'NodeReroute', 'ShaderNodeMixShader', 'ShaderNodeTexNoise', 'ShaderNodeTexImage', 'ShaderNodeBsdfDiffuse'):
    n = g.nodes.new(t)
    print('LABEL', t, repr(n.bl_label), repr(n.name), repr(n.label))
m = bpy.data.materials.new('x'); m.use_nodes = True
p = m.node_tree.nodes['Principled BSDF']
print('LINK', [ (s.name, s.type, s.is_linked) for s in p.inputs][:3])
print('POLY', hasattr(bpy.types.MeshPolygon, 'bl_rna') and 'material_index' in bpy.types.MeshPolygon.bl_rna.properties)
