# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The Blender files of `tests/test_blender_node.py`, written by Blender.

Run only by Blender's own Python, never imported by the suite:

    blender --background --factory-startup --disable-autoexec
            --python-exit-code 1 --python tests/blend_fixtures.py -- DIR
    ... -- DIR edited SIZE
    ... -- DIR painted RRGGBB

The first writes every fixture below into DIR; the second rewrites
`edited.blend` alone, its cube SIZE millimetres on a side; the third
rewrites `painted.blend` alone, its material's base colour the sRGB colour
`#RRGGBB` in Blender's linear values. No `.blend` is
committed (ADR-054's "no binary fixture"): these are generated once per
test session into `tests/blend_project/`, which ignores them. A previous
file is deleted before each is saved, so Blender leaves no `.blend1`
beside it. Writing a file runs none of the Python it carries.

Every scene is in millimetres (`METRIC`, unit scale 0.001) unless said:

- `single.blend`: one mesh object that renders, a 20 mm cube, each face
  divided in three, with a subdivision (viewport level 1, render level 2),
  a 2 mm solidify and a boolean difference opening a window through its +X
  wall, whose cutter is hidden with the eye switch and does not render,
  named with double spaces and a bullet; a camera and a light.
  The part a file of one rendered object gives without `blend_object`.
- `trio.blend`: three mesh objects that render, at x = -30, 0 and 30, the
  middle one a 20 mm cube with a subdivision at viewport level 1 and
  render level 2 and nothing else, the others 10 mm cubes; a curve
  `Guide`; a mesh `Cutter` that does not render. Selection, the
  inventory, viewport evaluation.
- `metres.blend`: Blender's factory units (`METRIC`, scale 1.0), a 0.02 m
  cube; `imperial.blend`: `IMPERIAL`, scale 0.3048, a cube of side 1;
  `unitless.blend`: `NONE`, the scale left at 0.5, a 20-unit cube. The
  units rule.
- `mirrored.blend`: a 20 mm cube scaled -1 along X at x = 30. Winding.
- `open.blend`: a 20 mm plane, not watertight; `empty.blend`: one mesh
  object with no geometry; `hidden.blend`: a cube with a subdivision,
  disabled in the viewport; `nothing.blend`: one cube that does not
  render. The refusals.
- `edited.blend`: a 10 mm cube, rewritten larger by a test to edit the
  master.
- `with_script.blend`: one cube that renders and a text block,
  `on_load.py`, registered to run when the file opens, which would write
  `with_script.ran` beside the file.
- `driven.blend`: a 20 mm cube whose subdivision viewport level, saved at
  2, is driven by `bpy.context.scene.frame_current * 2`, an expression only
  Python evaluates; `simple_driven.blend`: the same cube, its level saved
  at 0 and driven by `var * 2`, `var` the scene's frame, which is 1: an
  expression Blender evaluates without Python. The refusal of Python
  Blender did not run, and the driver that is not refused.
- `surfaces.blend` (`tests/test_blender_surface.py`, OpenSpec change
  `read-a-blend-parts-surface`, design Decision 8): one closed 10 mm cube
  per case, in a row along X 20 mm apart, each named for its case and,
  unless said, carrying one material of its own name, a Principled BSDF on
  the Surface of its one material output (target `ALL`). `Painted's values`
  are the car's Baltic blue: base colour linear `(0.0843762, 0.2462013,
  0.3712377)`, metallic 0.15, roughness 0.27, coat weight 0.5; `Painted
  twin` is a second material with those values.
  - `Painted`: Painted's values.
  - `Every input`: each of the nine inputs a surface carries away from its
    default: base colour linear `(0.5, 0.1, 0.05)`, metallic 0.3, roughness
    0.2, transmission 0.4, coat weight 0.6, coat roughness 0.1, sheen
    weight 0.7, sheen roughness 0.25, sheen tint linear `(0.2, 0.4, 0.8)`.
  - `Glass`: the car's glass, base colour `#a3c4cc` in linear values,
    roughness 0.09, transmission 0.91.
  - `No nodes`: a material that does not use nodes, though it holds the
    node tree Blender made when they were once switched on, display colour
    linear `(0.045, 0.1, 0.126)`, metallic 0, roughness 0.4.
  - `Past the slot`: one slot, every face's material index 3.
  - `Object slot`: its mesh's slot holds `Data red`, and the slot is linked
    to the object, which holds `Painted twin`.
  - `Rerouted`: Painted's values, the BSDF reaching the Surface through a
    reroute.
  - `Outside`: Painted's values, and IOR 1.5 and Emission Strength 2.
  - `Disabled input`: Painted's values, and Subsurface IOR 1.2, an input
    the BSDF's `RANDOM_WALK` subsurface method disables.
  - `Textured`: its Base Color fed by a Noise Texture.
  - `Normal mapped`: Painted's values, and its Normal fed by a Bump node.
  - `Mixed`: the Surface fed by a Mix Shader of the BSDF and a Diffuse
    BSDF.
  - `Nothing on the surface`: the Surface unlinked.
  - `Muted link`: the Surface link muted; `Muted node`: the BSDF muted.
  - `Cycles only`: its one output targets Cycles.
  - `Two outputs`: an output targeting EEVEE fed by a BSDF of Painted's
    values, beside the active output targeting Cycles fed by another BSDF
    (base colour linear `(0.8, 0.1, 0.1)`, roughness 0.9).
  - `Two materials`: two slots, `Painted twin` and `Another`, faces on
    both.
  - `Unused slot`: two slots, `Painted twin` and `Another`, every face on
    the first.
  - `Same twice`: two slots, both `Painted twin`, faces on both.
  - `Half empty`: two slots, `Painted twin` and an empty one, faces on
    both.
  - `Cut`: `Painted twin`, and a boolean difference (exact, materials
    transferred) by `Cut  •  cutter`, a 6 mm cube at one corner carrying
    `Cutter paint`, hidden with the eye switch and not rendering: as
    Blender evaluates it, the cube's slots hold both materials.
  - `Empty slot`: one empty slot, its faces on it; `Bare`: no slot.
  - `Bright`: a base colour set through Python to linear
    `(2.0, 0.5, -0.1)`, which Blender keeps as `(2.0, 0.5, 0.0)`.
  - `Over one`: Painted's values, and a Coat Weight set through Python to
    1.5, which Blender keeps.
- `painted.blend`: one cube, `Painted`, in one Principled material
  `Repaint` of base colour `#5288a4` in linear values, the rest Blender's
  defaults; `painted RRGGBB` rewrites it with another colour.
- `figure.blend` (`tests/test_figure_blender.py`, OpenSpec change
  `pose-a-figure-by-its-bones`, design Decision 11): a body the size of a
  person and its shirt on one armature. `Skeleton` has three bones, `hip`,
  `chest` attached to its end and `arm.L` attached to `chest` and not
  touching it; its object stands off the origin, turned and scaled by one
  factor, and holds a pose and an action. `Body` is a closed tube that
  climbs the trunk and turns along the arm, shaded smooth, its object
  turned and stretched, with a Subdivision (viewport level 1, render level
  2) and then the Armature; the vertices at each joint share two bones, and
  it carries the material `Skin`. `Shirt` is a closed box round the chest
  and the arm, shaded flat, its object mirrored and stretched, with the
  Armature alone. `figure_at_rest.blend` is the same scene without the pose
  and the action. `figure_posed.json` is what Blender makes of
  `figure.blend`, in millimetres in the scene's frame: `rest`, each
  object's vertices with the armature at rest, and each vertex's normal,
  and `states`, each with the turns given to the pose bones (by bone, in
  order, `[angle, axis]` in degrees about an axis of the scene) and each
  object's vertices.
- `figure_refused.blend`: one closed box per case on an armature, each named
  for what a figure refuses of it, or admits, all on `Skeleton` (`hip` and
  `chest`) unless said. `Subdivided after`: a Subdivision under the
  Armature. `Hidden after`: the same Subdivision, off in the viewport.
  `Preserving volume`, `Multi`, `Masked` and `Groups off`: that setting of
  the Armature modifier. `Twice`: two Armature modifiers. `Unattached`: no
  modifier. `Attached off`: its Armature off in the viewport. `Attached to
  nothing`: its Armature naming no object. `Unweighted`: eight vertices with
  no weight. `Open`: a box without its lid. `Elsewhere`: on `Second
  skeleton`. `Segmented` and `Beside the segments`: on `Segmented
  skeleton`, whose `chest` has four segments, the second weighted on `hip`
  alone. `Enveloped`: on `Enveloped skeleton`, whose `hip` multiplies by its
  envelope. `Controlled`: on `Controlled skeleton`, whose `control` has its
  Deform switch off and a weight on every vertex; `Uncarried`: there too,
  four vertices weighted on `control` alone.
"""

import json
import os
import sys
from math import radians

#: The scene's unit scale for millimetres.
MILLIMETRES = 0.001

#: The expression only Python evaluates, and the one Blender evaluates
#: itself.
PYTHON_DRIVER = 'bpy.context.scene.frame_current * 2'
SIMPLE_DRIVER = 'var * 2'

#: The car's Baltic blue, as its master writes it.
PAINTED = {'Base Color': (0.0843762, 0.2462013, 0.3712377, 1.0),
           'Metallic': 0.15, 'Roughness': 0.27, 'Coat Weight': 0.5}


#: The turns `figure_posed.json` holds Blender's answer to, by bone.
TURNS = (
    {'arm.L': [[90, [0, 1, 0]]]},
    {'chest': [[25, [1, 0, 0]], [-40, [0, 0, 1]]],
     'arm.L': [[-65, [0.6, 0.0, 0.8]]]},
    {'hip': [[50, [0, 1, 0]]], 'chest': [[-20, [0, 1, 0]]],
     'arm.L': [[30, [1, 0, 0]], [40, [0, 0, 1]]]},
)


def linear(hex_code):
    """An sRGB `RRGGBB` colour in Blender's linear values, alpha 1: the
    inverse of the sRGB curve of IEC 61966-2-1."""
    def channel(value):
        c = value / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(channel(int(hex_code[i:i + 2], 16))
                 for i in (0, 2, 4)) + (1.0,)


def main(directory, arguments):
    import bmesh  # Blender's own modules: this script runs nowhere else.
    import bpy

    def fresh(system='METRIC', scale=MILLIMETRES):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        units = bpy.context.scene.unit_settings
        units.system = system
        units.scale_length = scale
        bpy.context.scene.frame_set(1)

    def cube(name, size, location=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=size, location=location)
        made = bpy.context.active_object
        made.name = name
        return made

    def subdivision(owner, levels, render_levels):
        modifier = owner.modifiers.new('Subdivision', 'SUBSURF')
        modifier.levels = levels
        modifier.render_levels = render_levels
        return modifier

    def save(name):
        path = os.path.join(directory, name)
        for stale in (path, path + '1'):
            if os.path.exists(stale):
                os.remove(stale)
        bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)

    def edited(size):
        fresh()
        cube('Block', size)
        save('edited.blend')

    def principled(name, values=PAINTED):
        """A material of one Principled BSDF on the Surface of its one
        output, its inputs set to `values`: (material, BSDF, output)."""
        made = bpy.data.materials.new(name)
        made.use_nodes = True
        nodes = made.node_tree.nodes
        bsdf = nodes['Principled BSDF']
        set_inputs(bsdf, values)
        return made, bsdf, nodes['Material Output']

    def set_inputs(bsdf, values):
        # By name, over every input: a disabled input (`Subsurface IOR`
        # under `RANDOM_WALK`) is not found by its key.
        for key, value in values.items():
            socket, = (socket for socket in bsdf.inputs if socket.name == key)
            socket.default_value = value

    def surface_link(made):
        output = made.node_tree.nodes['Material Output']
        return output.inputs['Surface'].links[0]

    def painted(hex_code):
        fresh()
        made, _, _ = principled('Repaint', {'Base Color': linear(hex_code)})
        cube('Painted', 10).data.materials.append(made)
        save('painted.blend')

    def armature(name, bones):
        """An armature object `name` of `bones`: (name, head, tail, the bone
        it is attached to or None), in millimetres in its own frame."""
        bpy.ops.object.armature_add(location=(0, 0, 0))
        made = bpy.context.active_object
        made.name = made.data.name = name
        bpy.ops.object.mode_set(mode='EDIT')
        edit = made.data.edit_bones
        edit.remove(edit[0])
        for bone, head, tail, parent in bones:
            new = edit.new(bone)
            new.head, new.tail = head, tail
            if parent is not None:
                new.parent = edit[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        return made

    def mesh_object(name, vertices, faces, smooth):
        data = bpy.data.meshes.new(name)
        data.from_pydata(vertices, [], faces)
        data.validate(verbose=True)
        for polygon in data.polygons:
            polygon.use_smooth = smooth
        made = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(made)
        return made

    def outward(made):
        """Turn every face of a closed mesh outwards."""
        turned = bmesh.new()
        turned.from_mesh(made.data)
        bmesh.ops.recalc_face_normals(turned, faces=turned.faces[:])
        turned.to_mesh(made.data)
        turned.free()

    def weigh(made, weights):
        """`weights(vertex)` gives one vertex's weight by bone."""
        for vertex in made.data.vertices:
            for bone, weight in weights(vertex).items():
                group = (made.vertex_groups.get(bone)
                         or made.vertex_groups.new(name=bone))
                group.add([vertex.index], weight, 'REPLACE')

    def hang(made, on):
        modifier = made.modifiers.new('Armature', 'ARMATURE')
        modifier.object = on
        return modifier

    def world_vertices(made):
        """`made` as the viewport shows it: its vertices and their normals
        in the scene's frame, in millimetres as this scene's units are."""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        evaluated = made.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        matrix = evaluated.matrix_world.copy()
        direction = matrix.to_3x3().inverted().transposed()
        points = [list(matrix @ vertex.co) for vertex in mesh.vertices]
        normals = [list((direction @ vertex.normal).normalized())
                   for vertex in mesh.vertices]
        evaluated.to_mesh_clear()
        return points, normals

    def figure(posed):
        """The scene of `figure.blend`, with its pose and its action, or
        without either: (the armature, the body, the shirt)."""
        from mathutils import Euler, Matrix, Vector

        fresh()
        skeleton = armature('Skeleton', (
            ('hip', (0, 0, 0), (0, 0, 640), None),
            ('chest', (0, 0, 640), (0, 0, 1120), 'hip'),
            ('arm.L', (200, 0, 1080), (760, 0, 1080), 'chest')))
        skeleton.location = (120, -80, 40)
        skeleton.rotation_euler = (0.0, 0.0, radians(30))
        skeleton.scale = (1.25, 1.25, 1.25)
        bpy.context.view_layer.update()
        place = skeleton.matrix_world.copy()

        def smooth_step(value, start, end):
            part = min(1.0, max(0.0, (value - start) / (end - start)))
            return part * part * (3 - 2 * part)

        def shares(point):
            """The weights of a point of the armature's frame: the trunk by
            its height, the arm by its distance along it."""
            arm = smooth_step(point.x, 140, 300)
            chest = (1 - arm) * smooth_step(point.z, 540, 740)
            hip = (1 - arm) * (1 - smooth_step(point.z, 540, 740))
            return {bone: weight for bone, weight in
                    (('hip', hip), ('chest', chest), ('arm.L', arm))
                    if weight > 0}

        def placed(made, points, transform):
            """Put `made` where `points`, given in the armature's frame,
            stand, its own object frame being `transform`."""
            made.matrix_world = transform
            back = transform.inverted() @ place
            for vertex, point in zip(made.data.vertices, points):
                vertex.co = back @ point

        # The path of the tube's rings: up the trunk, then along the arm.
        path = [((0, 0, z), (0, 0, 1)) for z in range(20, 1000, 70)]
        path += [((30, 0, 1050), (1, 0, 1))]
        path += [((x, 0, 1080), (1, 0, 0)) for x in range(110, 760, 60)]
        sides, points, faces = 12, [], []
        for centre, along in path:
            along = Vector(along).normalized()
            across = Vector((0, 1, 0))
            other = along.cross(across)
            for k in range(sides):
                angle = radians(360 * k / sides)
                turned = Matrix.Rotation(angle, 3, along) @ across
                points.append(Vector(centre) + 60 * turned)
        for ring in range(len(path) - 1):
            for k in range(sides):
                low, high = ring * sides, (ring + 1) * sides
                following = (k + 1) % sides
                faces.append((low + k, low + following, high + following,
                              high + k))
        faces.append(tuple(range(sides)))
        faces.append(tuple(len(points) - sides + k for k in range(sides)))
        body = mesh_object('Body', points, faces, smooth=True)
        weigh(body, lambda vertex: shares(points[vertex.index]))
        placed(body, points,
               Matrix.LocRotScale(Vector((40, 10, 700)),
                                  Euler((0.3, 0.0, 0.5)),
                                  Vector((1.0, 1.4, 0.8))))
        outward(body)
        body.data.materials.append(principled('Skin', {
            'Base Color': linear('c58c6a'), 'Roughness': 0.55})[0])
        subdivision(body, 1, 2)
        hang(body, skeleton)

        # The shirt: a box of 8 cells along the arm by 4 up the chest.
        columns, rows = 8, 4
        points, faces, index = [], [], {}

        def at(i, j, k):
            key = (i, j, k)
            if key not in index:
                index[key] = len(points)
                points.append(Vector((-110 + 60 * i, -90 + 180 * j,
                                      760 + 110 * k)))
            return index[key]

        for i in range(columns):
            for k in range(rows):
                for j in (0, 1):
                    faces.append((at(i, j, k), at(i + 1, j, k),
                                  at(i + 1, j, k + 1), at(i, j, k + 1)))
            for k in (0, rows):
                faces.append((at(i, 0, k), at(i + 1, 0, k), at(i + 1, 1, k),
                              at(i, 1, k)))
        for i in (0, columns):
            for k in range(rows):
                faces.append((at(i, 0, k), at(i, 1, k), at(i, 1, k + 1),
                              at(i, 0, k + 1)))
        shirt = mesh_object('Shirt', points, faces, smooth=False)
        weigh(shirt, lambda vertex: shares(points[vertex.index]))
        placed(shirt, points,
               Matrix.LocRotScale(Vector((0, 60, 900)),
                                  Euler((0.0, 0.2, -0.4)),
                                  Vector((-1.0, 1.0, 1.6))))
        # Blender sees the winding in the object's own frame, which the
        # mirrored placement turns over.
        outward(shirt)
        hang(shirt, skeleton)

        if posed:
            give(skeleton, {'chest': [[35, [0, 1, 0]]],
                            'arm.L': [[-50, [0, 1, 0]]]})
            for bone in skeleton.pose.bones:
                bone.keyframe_insert('rotation_quaternion', frame=1)
            give(skeleton, {'arm.L': [[70, [0, 0, 1]]]})
            for bone in skeleton.pose.bones:
                bone.keyframe_insert('rotation_quaternion', frame=40)
            bpy.context.scene.frame_set(1)
        return skeleton, body, shirt

    def give(skeleton, turns):
        """Turn the pose bones: each turn `[angle, axis]`, in degrees about
        an axis of the scene, the first innermost, every other bone at
        rest. A pose bone's rotation is in its own frame at rest."""
        from mathutils import Matrix, Vector

        placed = skeleton.matrix_world.to_3x3().normalized()
        for bone in skeleton.pose.bones:
            turn = Matrix.Identity(3)
            for angle, axis in turns.get(bone.name, ()):
                turn = Matrix.Rotation(radians(angle), 3, Vector(axis)) @ turn
            frame = placed @ bone.bone.matrix_local.to_3x3()
            bone.rotation_mode = 'QUATERNION'
            bone.rotation_quaternion = (
                frame.inverted() @ turn @ frame).to_quaternion()
        bpy.context.view_layer.update()

    def figures():
        figure(posed=False)
        save('figure_at_rest.blend')
        skeleton, body, shirt = figure(posed=True)
        save('figure.blend')

        skeleton.animation_data_clear()
        give(skeleton, {})
        rest = {}
        for made in (body, shirt):
            points, normals = world_vertices(made)
            rest[made.name] = {'vertices': points, 'normals': normals}
        states = []
        for turns in TURNS:
            give(skeleton, turns)
            states.append({'turns': turns, **{
                made.name: world_vertices(made)[0]
                for made in (body, shirt)}})
        with open(os.path.join(directory, 'figure_posed.json'),
                  'w') as stream:
            json.dump({'rest': rest, 'states': states}, stream)

    def refused_figures():
        fresh()
        trunk = (('hip', (0, 0, 0), (0, 0, 20), None),
                 ('chest', (0, 0, 20), (0, 0, 40), 'hip'))
        skeleton = armature('Skeleton', trunk)
        second = armature('Second skeleton', trunk)
        segmented = armature('Segmented skeleton', trunk)
        segmented.data.bones['chest'].bbone_segments = 4
        enveloped = armature('Enveloped skeleton', trunk)
        enveloped.data.bones['hip'].use_envelope_multiply = True
        controlled = armature('Controlled skeleton', (
            *trunk, ('control', (30, 0, 0), (30, 0, 20), None)))
        controlled.data.bones['control'].use_deform = False

        def by_height(vertex):
            return ({'hip': 1.0} if vertex.co.z < 15
                    else {'hip': 0.5, 'chest': 0.5} if vertex.co.z < 25
                    else {'chest': 1.0})

        def hanging(name, on=skeleton, weights=by_height, lid=True):
            """A closed box 40 high in four rings of four vertices, at
            z = 0, 10, 30 and 40, weighted by height."""
            points = [(x, y, z) for z in (0, 10, 30, 40)
                      for x, y in ((-5, -5), (5, -5), (5, 5), (-5, 5))]
            faces = [(4 * ring + k, 4 * ring + (k + 1) % 4,
                      4 * ring + 4 + (k + 1) % 4, 4 * ring + 4 + k)
                     for ring in range(3) for k in range(4)]
            faces += [(3, 2, 1, 0)] + ([(12, 13, 14, 15)] if lid else [])
            made = mesh_object(name, points, faces, smooth=False)
            weigh(made, weights)
            return made, hang(made, on) if on is not None else None

        subdivision(hanging('Subdivided after')[0], 1, 1)
        subdivision(hanging('Hidden after')[0], 1, 1).show_viewport = False
        hanging('Preserving volume')[1].use_deform_preserve_volume = True
        hanging('Multi')[1].use_multi_modifier = True
        masked, modifier = hanging('Masked')
        masked.vertex_groups.new(name='mask').add([0, 1], 1.0, 'REPLACE')
        modifier.vertex_group = 'mask'
        _, modifier = hanging('Groups off')
        modifier.use_vertex_groups = False
        modifier.use_bone_envelopes = True
        hang(hanging('Twice')[0], second).name = 'Second armature'
        hanging('Unattached', on=None)
        hanging('Attached off')[1].show_viewport = False
        hanging('Attached to nothing')[1].object = None
        hanging('Unweighted', weights=lambda vertex: (
            {'hip': 1.0} if vertex.co.z < 20 else {}))
        hanging('Open', lid=False)
        hanging('Elsewhere', on=second)
        hanging('Segmented', on=segmented)
        hanging('Beside the segments', on=segmented,
                weights=lambda vertex: {'hip': 1.0})
        hanging('Enveloped', on=enveloped)
        hanging('Controlled', on=controlled, weights=lambda vertex: {
            'control': 1.0, 'hip': 0.25, 'chest': 0.25})
        hanging('Uncarried', on=controlled, weights=lambda vertex: (
            {'control': 1.0} if vertex.co.z > 35 else {'hip': 1.0}))
        save('figure_refused.blend')

    if arguments:
        kind, value = arguments
        assert kind in ('edited', 'painted'), arguments
        if kind == 'edited':
            edited(float(value))
        else:
            painted(value)
        return

    fresh()
    panel = cube('Radiator opening  •  folded return', 20)
    # Each face divided in three first: on the bare cube's six faces, the
    # window below leaves n-gons Blender triangulates with two degenerate
    # triangles and an edge of four faces.
    divided = bmesh.new()
    divided.from_mesh(panel.data)
    bmesh.ops.subdivide_edges(divided, edges=divided.edges[:], cuts=2,
                              use_grid_fill=True)
    divided.to_mesh(panel.data)
    divided.free()
    subdivision(panel, 1, 2)
    panel.modifiers.new('Return', 'SOLIDIFY').thickness = 2
    # A window through the +X wall, both skins of it: x from 5 to 15,
    # y and z within 3 of the axis.
    cutter = cube('Opening  •  cutter', 1, location=(10, 0, 0))
    cutter.scale = (10, 6, 6)
    opening = panel.modifiers.new('Opening', 'BOOLEAN')
    opening.operation = 'DIFFERENCE'
    opening.object = cutter
    cutter.display_type = 'WIRE'
    cutter.hide_render = True
    cutter.hide_set(True)
    bpy.ops.object.camera_add(location=(60, -60, 40))
    bpy.ops.object.light_add(type='POINT', location=(0, 0, 60))
    save('single.blend')

    fresh()
    cube('Front  •  block', 10, location=(-30, 0, 0))
    subdivision(cube('Centre  •  block', 20), 1, 2)
    cube('Rear  •  block', 10, location=(30, 0, 0))
    bpy.ops.curve.primitive_bezier_curve_add(location=(0, 30, 0))
    bpy.context.active_object.name = 'Guide'
    cube('Cutter', 4, location=(0, -30, 0)).hide_render = True
    save('trio.blend')

    fresh('METRIC', 1.0)
    cube('Cube', 0.02)
    save('metres.blend')

    fresh('IMPERIAL', 0.3048)
    cube('Cube', 1)
    save('imperial.blend')

    fresh('NONE', 0.5)
    cube('Cube', 20)
    save('unitless.blend')

    fresh()
    cube('Cube', 20, location=(30, 0, 0)).scale = (-1, 1, 1)
    save('mirrored.blend')

    fresh()
    bpy.ops.mesh.primitive_plane_add(size=20)
    bpy.context.active_object.name = 'Sheet'
    save('open.blend')

    fresh()
    nothing = bpy.data.objects.new('Nothing', bpy.data.meshes.new('Nothing'))
    bpy.context.scene.collection.objects.link(nothing)
    save('empty.blend')

    fresh()
    hidden = cube('Cube', 20)
    subdivision(hidden, 1, 1)
    hidden.hide_viewport = True
    save('hidden.blend')

    fresh()
    cube('Cube', 20).hide_render = True
    save('nothing.blend')

    edited(10)

    fresh()
    cube('Cube', 20)
    marker = os.path.join(directory, 'with_script.ran')
    text = bpy.data.texts.new('on_load.py')
    text.write(f"open({marker!r}, 'w').write('ran')\n")
    text.use_module = True
    save('with_script.blend')

    fresh()
    driven = subdivision(cube('Cube', 20), 2, 2)
    curve = driven.driver_add('levels')
    curve.driver.type = 'SCRIPTED'
    curve.driver.expression = PYTHON_DRIVER
    save('driven.blend')

    fresh()
    driven = subdivision(cube('Cube', 20), 0, 2)
    curve = driven.driver_add('levels')
    curve.driver.type = 'SCRIPTED'
    variable = curve.driver.variables.new()
    variable.name = 'var'
    variable.type = 'SINGLE_PROP'
    variable.targets[0].id_type = 'SCENE'
    variable.targets[0].id = bpy.context.scene
    variable.targets[0].data_path = 'frame_current'
    curve.driver.expression = SIMPLE_DRIVER
    save('simple_driven.blend')

    painted('5288a4')

    fresh()
    row = []

    def case(name, *materials):
        """The next closed 10 mm cube of the row, its slots holding
        `materials` (None an empty slot)."""
        made = cube(name, 10, location=(20 * len(row), 0, 0))
        row.append(made)
        for material in materials:
            made.data.materials.append(material)
        return made

    def faces_on(made, indices):
        """Each face's material index, cycling through `indices`."""
        for k, polygon in enumerate(made.data.polygons):
            polygon.material_index = indices[k % len(indices)]

    twin, _, _ = principled('Painted twin')
    another, _, _ = principled('Another', {'Base Color': (0.8, 0.1, 0.1, 1)})

    case('Painted', principled('Painted')[0])
    case('Every input', principled('Every input', {
        'Base Color': (0.5, 0.1, 0.05, 1.0), 'Metallic': 0.3,
        'Roughness': 0.2, 'Transmission Weight': 0.4, 'Coat Weight': 0.6,
        'Coat Roughness': 0.1, 'Sheen Weight': 0.7, 'Sheen Roughness': 0.25,
        'Sheen Tint': (0.2, 0.4, 0.8, 1.0)})[0])
    case('Glass', principled('Glass', {
        'Base Color': linear('a3c4cc'), 'Roughness': 0.09,
        'Transmission Weight': 0.91})[0])

    bare_material = bpy.data.materials.new('No nodes')
    # A node tree it does not use, which Blender ignores: made, then off.
    bare_material.use_nodes = True
    bare_material.use_nodes = False
    bare_material.diffuse_color = (0.045, 0.1, 0.126, 1.0)
    bare_material.metallic = 0.0
    bare_material.roughness = 0.4
    case('No nodes', bare_material)

    faces_on(case('Past the slot', principled('Past the slot')[0]), [3])

    red, _, _ = principled('Data red', {'Base Color': (1.0, 0.0, 0.0, 1.0)})
    linked = case('Object slot', red)
    linked.material_slots[0].link = 'OBJECT'
    linked.material_slots[0].material = twin

    made, bsdf, output = principled('Rerouted')
    reroute = made.node_tree.nodes.new('NodeReroute')
    made.node_tree.links.remove(surface_link(made))
    made.node_tree.links.new(bsdf.outputs[0], reroute.inputs[0])
    made.node_tree.links.new(reroute.outputs[0], output.inputs['Surface'])
    case('Rerouted', made)

    case('Outside', principled('Outside', {
        **PAINTED, 'IOR': 1.5, 'Emission Strength': 2.0})[0])
    case('Disabled input', principled('Disabled input', {
        **PAINTED, 'Subsurface IOR': 1.2})[0])

    made, bsdf, _ = principled('Textured')
    noise = made.node_tree.nodes.new('ShaderNodeTexNoise')
    made.node_tree.links.new(noise.outputs['Color'], bsdf.inputs['Base Color'])
    case('Textured', made)

    made, bsdf, _ = principled('Normal mapped')
    bump = made.node_tree.nodes.new('ShaderNodeBump')
    made.node_tree.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    case('Normal mapped', made)

    made, bsdf, output = principled('Mixed')
    mix = made.node_tree.nodes.new('ShaderNodeMixShader')
    diffuse = made.node_tree.nodes.new('ShaderNodeBsdfDiffuse')
    made.node_tree.links.remove(surface_link(made))
    made.node_tree.links.new(bsdf.outputs[0], mix.inputs[1])
    made.node_tree.links.new(diffuse.outputs[0], mix.inputs[2])
    made.node_tree.links.new(mix.outputs[0], output.inputs['Surface'])
    case('Mixed', made)

    made, _, _ = principled('Nothing on the surface')
    made.node_tree.links.remove(surface_link(made))
    case('Nothing on the surface', made)

    made, _, _ = principled('Muted link')
    surface_link(made).is_muted = True
    case('Muted link', made)

    made, bsdf, _ = principled('Muted node')
    bsdf.mute = True
    case('Muted node', made)

    made, _, output = principled('Cycles only')
    output.target = 'CYCLES'
    case('Cycles only', made)

    made, bsdf, output = principled('Two outputs', {
        'Base Color': (0.8, 0.1, 0.1, 1.0), 'Roughness': 0.9})
    output.target = 'CYCLES'
    eevee = made.node_tree.nodes.new('ShaderNodeOutputMaterial')
    eevee.target = 'EEVEE'
    shown = made.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    set_inputs(shown, PAINTED)
    made.node_tree.links.new(shown.outputs[0], eevee.inputs['Surface'])
    output.is_active_output = True
    case('Two outputs', made)

    faces_on(case('Two materials', twin, another), [0, 1])
    case('Unused slot', twin, another)
    faces_on(case('Same twice', twin, twin), [0, 1])
    faces_on(case('Half empty', twin, None), [0, 1])

    cut = case('Cut', twin)
    cutter = cube('Cut  •  cutter', 6, location=(20 * (len(row) - 1) + 5,
                                                  5, 5))
    cutter.data.materials.append(
        principled('Cutter paint', {'Base Color': (0.1, 0.1, 0.8, 1)})[0])
    cutter.hide_render = True
    cutter.hide_set(True)
    boolean = cut.modifiers.new('Cut', 'BOOLEAN')
    boolean.operation = 'DIFFERENCE'
    boolean.solver = 'EXACT'
    boolean.material_mode = 'TRANSFER'
    boolean.object = cutter

    case('Empty slot', None)
    case('Bare')
    case('Bright', principled('Bright', {
        'Base Color': (2.0, 0.5, -0.1, 1.0)})[0])
    case('Over one', principled('Over one', {
        **PAINTED, 'Coat Weight': 1.5})[0])
    save('surfaces.blend')

    figures()
    refused_figures()


if __name__ == '__main__':
    arguments = sys.argv[sys.argv.index('--') + 1:]
    main(arguments[0], arguments[1:])
