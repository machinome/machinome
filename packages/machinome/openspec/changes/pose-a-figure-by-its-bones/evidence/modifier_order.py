# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""How far a body bent outside Blender stands from Blender's own.

    blender --background --threads 1 --factory-startup --disable-autoexec \
        --python-exit-code 1 --python modifier_order.py

A tube 600 long and 60 in radius, two bones meeting at its middle, the
weights shared over the 200 between; the upper bone turned about X. Each row
is one stack of modifiers, `S` a Subdivision at level 2 and `A` the Armature,
in stack order, and `preserve` the Armature's Preserve Volume. The rest
surface and its weights are read with the armature at rest and bent by the
plain weighted sum; the distances are to the vertices Blender gives for the
same turn, in the file's units, one of which stands for a millimetre.
Prints `PROBE` and the rows. Writes nothing."""

import bpy, math, json
from mathutils import Matrix, Vector
def build(order, preserve=False, unweighted=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = bpy.data.armatures.new('A'); ao = bpy.data.objects.new('Skel', arm)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    a = arm.edit_bones.new('low'); a.head=(0,0,0); a.tail=(0,0,300)
    b = arm.edit_bones.new('high'); b.head=(0,0,300); b.tail=(0,0,600); b.parent=a; b.roll=0.7
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=60, depth=600, location=(0,0,300))
    o = bpy.context.object
    me = o.data
    # rings along z
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    vertical=[e for e in bm.edges if abs((e.verts[0].co-e.verts[1].co).z)>1]
    bmesh.ops.subdivide_edges(bm, edges=vertical, cuts=7)
    bm.to_mesh(me); bm.free()
    gl=o.vertex_groups.new(name='low'); gh=o.vertex_groups.new(name='high')
    for v in me.vertices:
        z=v.co.z+300
        t=min(1,max(0,(z-200)/200))
        if t<1: gl.add([v.index],1-t,'REPLACE')
        if t>0: gh.add([v.index],t,'REPLACE')
    for kind in order:
        if kind=='A':
            m=o.modifiers.new('arm','ARMATURE'); m.object=ao; m.use_deform_preserve_volume=preserve
        else:
            m=o.modifiers.new('sub','SUBSURF'); m.levels=2
    return ao,o
def read(o):
    dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg)
    m=e.to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    mw=e.matrix_world.copy()
    names=[g.name for g in o.vertex_groups]
    pts=[mw@v.co for v in m.vertices]
    ws=[{names[g.group]:g.weight for g in v.groups} for v in m.vertices]
    tris=[tuple(t.vertices) for t in (m.calc_loop_triangles() or m.loop_triangles)]
    e.to_mesh_clear()
    return pts,ws,tris
def trial(order, preserve=False, angle=70):
    ao,o=build(order,preserve)
    ao.data.pose_position='REST'; bpy.context.view_layer.update()
    rest,ws,tris=read(o)
    ao.data.pose_position='POSE'
    pb=ao.pose.bones['high']
    R=Matrix.Rotation(math.radians(angle),4,Vector((1,0,0)))
    h=ao.data.bones['high'].head_local
    G=Matrix.Translation(h)@R@Matrix.Translation(-h)
    pb.matrix=G@ao.data.bones['high'].matrix_local
    bpy.context.view_layer.update()
    posed,_,_=read(o)
    worst=0; mean=0
    for p,w,q in zip(rest,ws,posed):
        s=sum(w.values()); out=Vector((0,0,0))
        out=(p*w.get('low',0)+(G@p)*w.get('high',0))/s
        d=(out-q).length; worst=max(worst,d); mean+=d
    return {'order':order,'preserve':preserve,'angle':angle,'vertices':len(rest),'worst_mm':worst,'mean_mm':mean/len(rest),'weightless':sum(1 for w in ws if not w)}
res=[trial('SA'),trial('A'),trial('AS'),trial('AS',angle=30),trial('A',True),trial('A',True,30)]
print('PROBE',json.dumps(res,indent=1))
