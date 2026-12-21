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
"""

import os
import sys

#: The scene's unit scale for millimetres.
MILLIMETRES = 0.001

#: The expression only Python evaluates, and the one Blender evaluates
#: itself.
PYTHON_DRIVER = 'bpy.context.scene.frame_current * 2'
SIMPLE_DRIVER = 'var * 2'

#: The car's Baltic blue, as its master writes it.
PAINTED = {'Base Color': (0.0843762, 0.2462013, 0.3712377, 1.0),
           'Metallic': 0.15, 'Roughness': 0.27, 'Coat Weight': 0.5}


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


if __name__ == '__main__':
    arguments = sys.argv[sys.argv.index('--') + 1:]
    main(arguments[0], arguments[1:])
