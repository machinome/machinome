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
per object read, in name order: its name, whether Blender evaluated it, and
when it did its world matrix and its vertex and triangle counts) and
`unread` (the objects other than the requested one whose reading raised).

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
              'matrix': None, 'vertices': 0, 'triangles': 0}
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
    }

    with open(os.path.join(output, 'result.json'), 'w') as stream:
        json.dump(result, stream)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
