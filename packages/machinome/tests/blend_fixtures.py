# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The Blender files of `tests/test_blender_node.py`, written by Blender.

Run only by Blender's own Python, never imported by the suite:

    blender --background --factory-startup --disable-autoexec
            --python-exit-code 1 --python tests/blend_fixtures.py -- DIR
    ... -- DIR edited SIZE

The first writes every fixture below into DIR; the second rewrites
`edited.blend` alone, its cube SIZE millimetres on a side. No `.blend` is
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
"""

import os
import sys

#: The scene's unit scale for millimetres.
MILLIMETRES = 0.001

#: The expression only Python evaluates, and the one Blender evaluates
#: itself.
PYTHON_DRIVER = 'bpy.context.scene.frame_current * 2'
SIMPLE_DRIVER = 'var * 2'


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

    if arguments:
        kind, size = arguments
        assert kind == 'edited', arguments
        edited(float(size))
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


if __name__ == '__main__':
    arguments = sys.argv[sys.argv.index('--') + 1:]
    main(arguments[0], arguments[1:])
