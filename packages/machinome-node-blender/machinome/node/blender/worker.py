# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Executed only by Blender's own Python; never imported by the package.

    blender --background --threads 1 --factory-startup --disable-autoexec
            --python-exit-code 1 --python worker.py -- REQUEST

`REQUEST` is a JSON file naming the `.blend` (`source`), the object the
node that started the run asks for, or null (`object`), and the directory
the results go to (`output`). The worker opens the file, evaluates it as
the viewport does and describes every object of the scene. It then reads
the file, not one object: the requested object, when the scene holds it and
it is a mesh, and every mesh object whose own render switch is on, so that
one run serves every part of the file a build needs. Each object read is
handed back as two raw little-endian arrays, `<k>.f32` (three float32
coordinates per vertex, in the object's own frame) and `<k>.i32` (three
int32 vertex indices per triangle, as Blender triangulates the evaluated
mesh), for the k-th object read. `result.json`, written last, says what was
found: Blender's version, the scene's unit system and unit scale, whether
Blender reported Python it did not run, the inventory, `objects` (one record
per object read, in name order: its name, whether Blender evaluated it,
when it did its world matrix and its vertex and triangle counts, and
`materials`, its material slots as Blender evaluates the object, in slot
order: each slot's material's name, null for an empty slot, `[]` for an
object with no slot; the faces' material indices are not read, since
Blender can give an evaluated face a different one on each run of one
file), `unread` (the objects other than the requested one whose reading
raised), `at_rest` (what a figure needs of each object read that has an
Armature modifier, by name, below), `materials` (every material of the file
by name: whether it uses
nodes, its display colour, metallic and roughness, and `surface`, what
feeds the Surface of its material output for EEVEE, followed through
reroutes, with every input of an unmuted Principled BSDF found there: its
name, type, whether Blender enables it, its value and the label of the node
feeding it; or `error` alone, the exception in one line, for a material
whose reading raised) and `principled` (every input of a Principled BSDF
Blender makes fresh, the defaults the node compares with).

`at_rest` is read last, once everything above is written, with the armatures
at their rest position, set in memory: the file is never saved. An object's
record there has its world matrix, vertex and triangle counts; the armature
of its first Armature modifier that the viewport shows and that names one,
or null (`armature`, its name,
`armature_matrix`, its world matrix, and `bones`, each after the bone it is
attached to: name, parent, head in the armature's frame, and its Deform,
segments and Envelope Multiply settings); `groups`, the names of its vertex
groups; and `modifiers`, in stack order, each with its name, its type,
whether the viewport shows it and, for an Armature, the settings that decide
how it bends. Beside `<k>.f32` and `<k>.i32` it has five arrays:
`<k>.rest.f32` and `<k>.rest.i32`, the vertices and triangles at rest as
above; `<k>.normals.f32`, three float32 for each corner of each triangle, the
direction Blender lights that corner by, in the object's frame;
`<k>.counts.i32`, how many groups each vertex is in; `<k>.groups.i32` and
`<k>.weights.f32`, those groups and weights, vertex after vertex. An object
whose reading at rest raised has `error` alone, the exception in one line.

It uses `bpy` and the standard library only. It applies no selection rule:
which object is a node's part, every rule of geometry -- placement,
winding, units -- and every refusal are the node's, in the build's own
Python; the worker reports. An object Blender did not evaluate, an object
that reads no triangles, an object whose reading raised (other than the
requested one) and the report of Python not run are results, exit 0;
anything else (a file Blender cannot open, a failure in evaluation, a
failure reading the requested object) raises, which `--python-exit-code 1`
makes Blender's exit status.
"""

import json
import os
import sys
import traceback
from array import array


def _corner(matrix, point):
    """`point` (local) placed by `matrix` (rows), in world coordinates."""
    return [sum(matrix[row][column] * value
                for column, value in enumerate((*point, 1.0)))
            for row in range(3)]


def _bounds(evaluated):
    """The world bounds of an object's bound box, as two corners."""
    matrix = [list(row) for row in evaluated.matrix_world]
    corners = [_corner(matrix, tuple(corner))
               for corner in evaluated.bound_box]
    return [[min(corner[axis] for corner in corners) for axis in range(3)],
            [max(corner[axis] for corner in corners) for axis in range(3)]]


def _describe(obj, depsgraph):
    """One line of the inventory: what the object is, whether its own
    render switch is on, its modifiers in stack order and, for a mesh, its
    world bounds from the evaluated bound box (the cage's when Blender did
    not evaluate it)."""
    entry = {'name': obj.name, 'type': obj.type,
             'renders': not obj.hide_render,
             'modifiers': [modifier.type for modifier in obj.modifiers],
             'bounds': None}
    if obj.type == 'MESH':
        entry['bounds'] = _bounds(obj.evaluated_get(depsgraph))
    return entry


def _write(output, name, values):
    if sys.byteorder != 'little':
        values.byteswap()
    with open(os.path.join(output, name), 'wb') as stream:
        values.tofile(stream)


def _read(obj, depsgraph, output, k):
    """Read one mesh object as Blender evaluated it into `<k>.f32` and
    `<k>.i32`, and return its record.

    Disabled in the viewport, or in a collection that is, or excluded from
    the view layer, the object is not evaluated: Blender hands back the
    original, whose mesh is the bare cage without its modifiers. It is then
    recorded as not evaluated, with no arrays."""
    evaluated = obj.evaluated_get(depsgraph)
    record = {'name': obj.name, 'evaluated': bool(evaluated.is_evaluated),
              'matrix': None, 'vertices': 0, 'triangles': 0,
              'materials': [None if slot.material is None
                            else slot.material.name
                            for slot in evaluated.material_slots]}
    if not record['evaluated']:
        return record
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices = array('f', bytes(4 * 3 * len(mesh.vertices)))
        mesh.vertices.foreach_get('co', vertices)
        triangles = array('i', bytes(4 * 3 * len(mesh.loop_triangles)))
        mesh.loop_triangles.foreach_get('vertices', triangles)
    finally:
        evaluated.to_mesh_clear()
    _write(output, f'{k}.f32', vertices)
    _write(output, f'{k}.i32', triangles)
    record['matrix'] = [value for row in evaluated.matrix_world
                        for value in row]
    record['vertices'] = len(vertices) // 3
    record['triangles'] = len(triangles) // 3
    return record


def _bone(bone):
    """One bone of an armature: its name, the bone it is attached to, its
    head at rest in the armature's frame, and the settings that decide what
    it moves and how."""
    return {'name': bone.name,
            'parent': None if bone.parent is None else bone.parent.name,
            'head': [float(value) for value in bone.head_local],
            'deform': bool(bone.use_deform),
            'segments': int(bone.bbone_segments),
            'envelope_multiply': bool(bone.use_envelope_multiply)}


def _parents_first(bones):
    """The bones of an armature, each after the one it is attached to."""
    ordered = []

    def take(bone):
        ordered.append(bone)
        for child in bone.children:
            take(child)

    for bone in bones:
        if bone.parent is None:
            take(bone)
    return ordered


def _modifier(modifier):
    entry = {'name': modifier.name, 'type': modifier.type,
             'viewport': bool(modifier.show_viewport)}
    if modifier.type == 'ARMATURE':
        entry.update(
            armature=(None if modifier.object is None
                      else modifier.object.name),
            preserve_volume=bool(modifier.use_deform_preserve_volume),
            multi_modifier=bool(modifier.use_multi_modifier),
            vertex_group=modifier.vertex_group,
            vertex_groups=bool(modifier.use_vertex_groups))
    return entry


def _armature_of(obj):
    """The armature object that bends `obj`: that of the first Armature
    modifier the viewport shows and that names one, or None."""
    return next((modifier.object for modifier in obj.modifiers
                 if modifier.type == 'ARMATURE' and modifier.show_viewport
                 and modifier.object is not None), None)


def _corner_normals(mesh):
    """Three float32 for each corner of each loop triangle of `mesh`, in the
    triangles' own order."""
    if hasattr(mesh, 'calc_normals_split'):  # Blender before 4.1
        mesh.calc_normals_split()
        return array('f', (value for triangle in mesh.loop_triangles
                           for normal in triangle.split_normals
                           for value in normal))
    normals = mesh.corner_normals
    return array('f', (value for triangle in mesh.loop_triangles
                       for loop in triangle.loops
                       for value in normals[loop].vector))


def _read_at_rest(obj, depsgraph, output, k):
    """Read one mesh object with its armature at rest into the arrays of the
    k-th object, and return its record."""
    evaluated = obj.evaluated_get(depsgraph)
    # The vertices keep their weights only when every data layer is asked
    # for.
    mesh = evaluated.to_mesh(preserve_all_data_layers=True,
                             depsgraph=depsgraph)
    try:
        mesh.calc_loop_triangles()
        normals = _corner_normals(mesh)
        vertices = array('f', bytes(4 * 3 * len(mesh.vertices)))
        mesh.vertices.foreach_get('co', vertices)
        triangles = array('i', bytes(4 * 3 * len(mesh.loop_triangles)))
        mesh.loop_triangles.foreach_get('vertices', triangles)
        counts = array('i', (len(vertex.groups) for vertex in mesh.vertices))
        shares = [(share.group, share.weight) for vertex in mesh.vertices
                  for share in vertex.groups]
    finally:
        evaluated.to_mesh_clear()
    _write(output, f'{k}.rest.f32', vertices)
    _write(output, f'{k}.rest.i32', triangles)
    _write(output, f'{k}.normals.f32', normals)
    _write(output, f'{k}.counts.i32', counts)
    _write(output, f'{k}.groups.i32', array('i', (one[0] for one in shares)))
    _write(output, f'{k}.weights.f32', array('f', (one[1] for one in shares)))
    record = {
        'matrix': [value for row in evaluated.matrix_world for value in row],
        'vertices': len(vertices) // 3, 'triangles': len(triangles) // 3,
        'armature': None, 'armature_matrix': None, 'bones': [],
        'groups': [group.name for group in evaluated.vertex_groups],
        'modifiers': [_modifier(modifier) for modifier in obj.modifiers]}
    armature = _armature_of(obj)
    if armature is not None:
        standing = armature.evaluated_get(depsgraph)
        record.update(
            armature=armature.name,
            armature_matrix=[value for row in standing.matrix_world
                             for value in row],
            bones=[_bone(bone) for bone in
                   _parents_first(armature.data.bones)])
    return record


def _at_rest(bpy, scene, objects, output):
    """What a figure needs of each object of `objects`, the records already
    written, that Blender evaluated and that has an Armature modifier, by
    name. A file with none is not evaluated again."""
    hung = [(k, scene.objects[record['name']])
            for k, record in enumerate(objects) if record['evaluated']]
    hung = [(k, obj) for k, obj in hung
            if any(modifier.type == 'ARMATURE' for modifier in obj.modifiers)]
    if not hung:
        return {}
    for _, obj in hung:
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE' and modifier.object is not None:
                modifier.object.data.pose_position = 'REST'
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    read = {}
    for k, obj in hung:
        try:
            read[obj.name] = _read_at_rest(obj, depsgraph, output, k)
        except Exception as error:
            # A figure of this object is refused; its rigid part is not.
            traceback.print_exc()
            read[obj.name] = {'error': f'{type(error).__name__}: {error}'}
    return read


def _value(socket):
    """A socket's value as JSON: a number, a list for a colour or a vector,
    None for a socket with none."""
    value = getattr(socket, 'default_value', None)
    if value is None or isinstance(value, (int, float)):
        return value
    return [float(item) for item in value]


def _inputs(node):
    """Every input of `node`, in its order: name, type, whether Blender
    enables it, value, and the label of the node linked into it, a reroute
    included, or None."""
    return [{'name': socket.name, 'type': socket.type,
             'enabled': bool(socket.enabled), 'value': _value(socket),
             'linked': (socket.links[0].from_node.bl_label
                        if socket.is_linked and socket.links else None)}
            for socket in node.inputs]


def _surface(material):
    """What feeds the Surface of the material output Blender's real-time
    renderer takes: `node` and `label` of the node found there, through any
    reroutes, whether it is `muted`, and its `inputs` when it is an unmuted
    Principled BSDF; or `nothing`, why no node feeds it: `no_output`,
    `unlinked` or `muted_link`."""
    found = {'node': None, 'label': None, 'muted': False, 'nothing': None,
             'inputs': None}
    output = material.node_tree.get_output_node('EEVEE')
    if output is None:
        return {**found, 'nothing': 'no_output'}
    socket = output.inputs['Surface']
    while True:
        if not socket.is_linked or not socket.links:
            return {**found, 'nothing': 'unlinked'}
        link = socket.links[0]
        if link.is_muted:
            return {**found, 'nothing': 'muted_link'}
        node = link.from_node
        if node.bl_idname != 'NodeReroute':
            break
        socket = node.inputs[0]
    found.update(node=node.bl_idname, label=node.bl_label,
                 muted=bool(node.mute))
    if node.bl_idname == 'ShaderNodeBsdfPrincipled' and not node.mute:
        found['inputs'] = _inputs(node)
    return found


def _material(material):
    """One material of the file: whether it uses nodes, its display colour
    (linear), metallic and roughness, and what feeds its Surface when it
    uses nodes (Blender ignores a node tree it does not use)."""
    uses_nodes = bool(material.use_nodes and material.node_tree is not None)
    return {'use_nodes': uses_nodes,
            'diffuse_color': [float(value)
                              for value in material.diffuse_color],
            'metallic': float(material.metallic),
            'roughness': float(material.roughness),
            'surface': _surface(material) if uses_nodes else None}


def _materials(materials):
    """Every material of `materials` by name. One whose reading raises is
    recorded with `error`, the exception in one line, and the others are
    read: a part of another material is read all the same, and a part of
    this one is built without a surface."""
    read = {}
    for material in materials:
        try:
            read[material.name] = _material(material)
        except Exception as error:
            traceback.print_exc()
            read[material.name] = {
                'error': f'{type(error).__name__}: {error}'}
    return read


def _principled(bpy):
    """Every input of a Principled BSDF Blender makes now, in a node group
    made for it and removed after: the defaults of this Blender."""
    group = bpy.data.node_groups.new('machinome defaults', 'ShaderNodeTree')
    try:
        node = group.nodes.new('ShaderNodeBsdfPrincipled')
        return {'inputs': [{key: entry[key] for key in
                            ('name', 'type', 'enabled', 'value')}
                           for entry in _inputs(node)]}
    finally:
        bpy.data.node_groups.remove(group)


def main(request_path):
    import bpy  # Blender's own module: this script runs nowhere else.

    with open(request_path) as stream:
        request = json.load(stream)
    output = request['output']
    requested = request['object']

    bpy.ops.wm.open_mainfile(filepath=request['source'])
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    # Read after the evaluation, not after the opening: a driver whose
    # expression needs Python fails when the depsgraph evaluates it.
    python_not_run = bool(bpy.app.autoexec_fail)
    units = scene.unit_settings
    inventory = [_describe(obj, depsgraph) for obj in
                 sorted(scene.objects, key=lambda obj: obj.name)]

    # The requested object, when the scene holds it and it is a mesh, and
    # every mesh object whose own render switch is on: the candidates of a
    # part that names no object, and the parts of a file of several.
    wanted = sorted(obj.name for obj in scene.objects
                    if obj.type == 'MESH'
                    and (not obj.hide_render or obj.name == requested))
    objects, unread = [], []
    for name in wanted:
        obj = scene.objects[name]
        if name == requested:
            # The requested object's reading is not caught: its failure is
            # the run's, as Blender's exit status.
            objects.append(_read(obj, depsgraph, output, len(objects)))
            continue
        try:
            objects.append(_read(obj, depsgraph, output, len(objects)))
        except Exception:
            # Another part's object: its own part gets a run of its own.
            traceback.print_exc()
            unread.append(name)

    # After the objects are read, so nothing made here is evaluated with
    # them; the file is never saved.
    principled = _principled(bpy)
    materials = _materials(bpy.data.materials)

    # Last: it moves the armatures.
    at_rest = _at_rest(bpy, scene, objects, output)

    result = {
        'blender': bpy.app.version_string,
        'unit_system': units.system,
        'scale_length': units.scale_length,
        'python_not_run': python_not_run,
        'python_report': bpy.app.autoexec_fail_message if python_not_run
        else '',
        'inventory': inventory,
        'objects': objects,
        'unread': unread,
        'at_rest': at_rest,
        'materials': materials,
        'principled': principled,
    }

    with open(os.path.join(output, 'result.json'), 'w') as stream:
        json.dump(result, stream)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
