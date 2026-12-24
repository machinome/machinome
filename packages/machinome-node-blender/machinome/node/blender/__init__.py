# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The Blender node type: one mesh object of a committed `.blend` as a part.

A surface modelled in Blender -- a body panel, a fairing, a sculpted
handle -- is authored there and kept there: the `.blend` is the source,
and the mesh is derived from it by the build, never committed beside it.
`BlenderNode` names the file and, when it holds several parts, the object;
the node's artifact is that object as Blender itself evaluates it.

Blender is an external program, found as `blender` on PATH and run in the
background only when the artifact is stale, on one thread so that the same
file gives the same part on every build, with its factory settings and with
the file's Python disabled. Importing this package, declaring a class and
constructing a node run nothing and need no Blender.

A run reads the file, not one part: every mesh object that renders, and the
object the node that started it names. What it read is kept for the rest
of the process, for as long as the file is as it was read, so the stale
parts of one file built together share one run of Blender; a part naming an
object that does not render may need one more. A run that fails keeps
nothing.

- `machinome.node.blender`: `BlenderNode`, which runs Blender, selects its
  object from what Blender read, places it, converts it to millimetres and
  refuses every outcome that is not one mesh object Blender evaluated in
  full; and `FigureNode` and `Bone`, a person or another body beside the
  machine, whose parts are `BlenderNode`s that bend by the bones of their
  file;
- `machinome.node.blender.worker`: the script Blender's own Python runs,
  which reads the file through Blender's API and is never imported here.

The rules are the STL leaf's where they can be: the part is a mesh, it is
admitted only when it is a closed solid unless the node declares
`require_watertight = False`, and corrections are code, in an
`adjust(self, mesh)` hook.

The same run reads the object's material, and the part shows it as its
surface with nothing written in Python: the material its slots hold as
Blender evaluates the object, when it is a Principled BSDF of plain values
on the Surface Blender's real-time renderer takes, or a material without
nodes. What a part's surface cannot carry is said as a warning on the
logger `node.blender`, and refuses nothing. A `color` or a surface written
in Python takes the file's place, and a declared `Material` lies beneath
it.

What was read is kept beside the mesh, `<basepath>.surface.json`,
published just before the STL in the same preparation, so a build that
runs no Blender still knows it; the part shows whatever its last build
kept, and nothing before it is built. The node type's `source_recipe`
names the mesh and the surface, so a part built before the surface was
read is read once more, its STL written again with the same bytes. A kept
surface lost alone, its STL current, comes back only when the part is next
stale.

The run reads an object that hangs on a skeleton a second time, with the
skeleton at its rest position, and a part of a figure is made of that
reading: its mesh, the direction each corner is lit by, and the bones and
weights that move each vertex. It keeps a `.skin` file in place of the STL
(`machinome.node.figure`), and refuses an object Blender bends in any way
but by the weighted mean of its bones. A part that is not in a figure reads
nothing of it.
"""

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import trimesh

from machinome.node.figure import (Figure, FigureBone, holds, make_skin,
                                   posed_mesh, present_posed, publish_skin)
from machinome.node.leaf import LeafNode
from machinome.node.sources import (require_source_file, source_closure,
                                    ExternalSourceIdentity)
from machinome.source_generation import consumed_source

logger = logging.getLogger('node.blender')

#: How long Blender may take to read one file before it is stopped. The
#: longest run measured, reading all 99 rendered parts of a 68 MB master,
#: took 3.33 s from outside.
_TIMEOUT_SECONDS = 300

#: How much of Blender's standard error, then of its standard output, a
#: failure quotes.
_OUTPUT_TAIL = 4000

#: The script Blender runs, beside this module.
_WORKER = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                       'worker.py')

#: What Blender read of each file, for the rest of the process, keyed on an
#: observation of the file (its resolved path, device, inode, size and
#: times) as `StepNode` keys its documents: a miss for a path first drops
#: every entry for that path, so at most one reading per file lives, and a
#: file saved since is read again. An entry holds the file's facts (the
#: version, the units, the report of Python not run, the inventory), the
#: objects read with their arrays, those that hang on a skeleton read again
#: at rest, and the names of those whose reading raised. Only a run that
#: succeeded is kept.
_readings = {}

#: The surfaces kept beside the meshes, for the rest of the process, keyed on
#: an observation of the kept file (its path, size, inode and modification
#: time), as `_readings` is keyed on the master's: a newly published file is
#: a new inode, and so a new entry. An entry holds the surface, or None, and
#: its reports are said when the entry is made.
_kept = {}

#: The nine inputs of the Principled BSDF a surface carries, by their names
#: in Blender 4.0, each with the kind of value it is read from and the
#: `SurfaceMaterial` parameter it gives.
_READ = (('Base Color', 'RGBA', 'base_color'),
         ('Metallic', 'VALUE', 'metallic'),
         ('Roughness', 'VALUE', 'roughness'),
         ('Transmission Weight', 'VALUE', 'transmission_weight'),
         ('Coat Weight', 'VALUE', 'coat_weight'),
         ('Coat Roughness', 'VALUE', 'coat_roughness'),
         ('Sheen Weight', 'VALUE', 'sheen_weight'),
         ('Sheen Roughness', 'VALUE', 'sheen_roughness'),
         ('Sheen Tint', 'RGBA', 'sheen_tint'))

#: The fields of a kept surface, by their `SurfaceMaterial` names.
_FIELDS = ('name', 'base_color', 'metallic', 'roughness',
           'transmission_weight', 'coat_weight', 'coat_roughness',
           'sheen_weight', 'sheen_roughness', 'sheen_tint')

#: What a Surface fed by no Principled BSDF is said to have.
_NOTHING = {'no_output': 'has no material output for EEVEE',
            'unlinked': 'has nothing on its Surface output',
            'muted_link': 'has its Surface link muted'}


def _forget(path):
    for key in [key for key in _readings if key[0] == path]:
        del _readings[key]


def _srgb(linear):
    """One linear channel as a level of 0 to 255: the sRGB curve of IEC
    61966-2-1, rounded and clamped, as the core converts its own colours."""
    c = (12.92 * linear if linear <= 0.0031308
         else 1.055 * linear ** (1 / 2.4) - 0.055)
    return min(255, max(0, round(c * 255)))


def _hex(linear):
    """A colour of Blender's linear values as `#rrggbb`, its alpha
    dropped."""
    return '#' + ''.join(f'{_srgb(channel):02x}' for channel in linear[:3])


def _number(value):
    """A value Blender keeps in single precision, to six significant
    digits, its guaranteed decimal digits: 0.27000001072883606 is 0.27."""
    return float(f'{value:.6g}')


def _quoted(names):
    return ', '.join(repr(name) for name in names)


def _surface_of(slots, materials, principled, version):
    """What the object whose evaluated material `slots` are reads as:
    (the surface's fields, or None; the reports, each said in the node's
    voice). The first of the judgement's steps that applies decides."""
    held = []
    for name in slots:
        if name not in held:
            held.append(name)
    if all(name is None for name in held):
        return None, []
    if len(held) > 1:
        names = ', '.join('no material' if name is None else repr(name)
                          for name in held)
        return None, [
            f'no surface is read: as Blender evaluates it, its material '
            f'slots hold {len(held)} materials ({names}), and a part\'s '
            'surface is read from an object whose slots hold one material. '
            'Remove the slots it does not draw with, or give them all the '
            'same material; a boolean modifier whose materials are set to '
            "Transfer adds its cutter's."]
    name = held[0]
    material = materials.get(name)
    if material is None or 'error' in material:
        why = ('the file reports no material of that name'
               if material is None else material['error'])
        return None, [
            f'no surface is read: Blender could not read its material '
            f'{name!r} ({why}).']
    if not material['use_nodes']:
        return _made(name, {'base_color': _hex(material['diffuse_color']),
                            'metallic': _number(material['metallic']),
                            'roughness': _number(material['roughness'])})

    surface = material['surface']
    what = _NOTHING.get(surface['nothing'])
    if what is None and surface['node'] != 'ShaderNodeBsdfPrincipled':
        what = f"has a {surface['label']} on its Surface output"
    if what is None and surface['muted']:
        what = 'has its Principled BSDF muted'
    if what is not None:
        return None, [
            f'no surface is read: its material {name!r} {what}, and a '
            "part's surface is read from a Principled BSDF on the Surface "
            'output.']

    inputs = {entry['name']: entry for entry in surface['inputs']}
    missing = [key for key, kind, _ in _READ
               if key not in inputs or inputs[key]['type'] != kind]
    if missing:
        return None, [
            f'no surface is read: the Principled BSDF of Blender {version} '
            f'has no input {_quoted(missing)} of the kind this node reads, '
            'which it reads by the input names of Blender 4.0.']

    fed = [key for key, _, _ in _READ if inputs[key]['linked'] is not None]
    if fed:
        verb = 'is' if len(fed) == 1 else 'are'
        labels = ', '.join(inputs[key]['linked'] for key in fed)
        return None, [
            f'no surface is read: in its material {name!r}, {_quoted(fed)} '
            f'of the Principled BSDF {verb} fed by other nodes ({labels}), '
            "and a part's surface is read from plain values only."]

    values = {}
    for key, kind, parameter in _READ:
        value = inputs[key]['value']
        values[parameter] = _hex(value) if kind == 'RGBA' else _number(value)
    fields, reports = _made(name, values)
    if fields is None:
        return fields, reports

    defaults = {entry['name']: entry['value']
                for entry in principled['inputs']}
    read = {key for key, _, _ in _READ}
    outside = [entry for entry in surface['inputs']
               if entry['name'] not in read and entry['enabled']]
    fed = [entry for entry in outside if entry['linked'] is not None]
    unset = object()
    changed = [entry for entry in outside if entry['linked'] is None
               and defaults.get(entry['name'], unset) != entry['value']]
    if fed:
        labels = ', '.join(entry['linked'] for entry in fed)
        reports.append(
            f'its material {name!r} feeds '
            f"{_quoted(entry['name'] for entry in fed)} of the Principled "
            f'BSDF from other nodes ({labels}), which a part\'s surface does '
            'not carry; the part shows the rest of the material without '
            'them.')
    if changed:
        reports.append(
            f"its material {name!r} sets "
            f"{_quoted(entry['name'] for entry in changed)} away from "
            "Blender's defaults, which a part's surface does not carry; the "
            'part shows the rest of the material without them.')
    return fields, reports


def _made(name, values):
    """The fields of the `SurfaceMaterial` named `name` of `values`, and
    no report; or None and the refusal, when it refuses one."""
    from machinome.material import SurfaceMaterial
    try:
        made = SurfaceMaterial(name, **values)
    except ValueError as error:
        return None, [f'no surface is read: its material {name!r} gives '
                      f'{error}']
    return {field: getattr(made, field) for field in _FIELDS}, []


def _kept_surface(path):
    """What is kept at `path`, from this process's entry for the file as it
    is: ((the surface or None, the object's name, the reports), whether the
    entry was made now); or None when nothing is kept there. No currency
    question is asked: the surface kept beside a mesh is the one read with
    it."""
    try:
        observed = os.stat(path)
    except FileNotFoundError:
        return None
    key = (path, observed.st_size, observed.st_ino, observed.st_mtime_ns)
    entry = _kept.get(key)
    if entry is not None:
        return entry, False
    for stale in [stale for stale in _kept if stale[0] == path]:
        del _kept[stale]
    with open(path) as stream:
        kept = json.load(stream)
    surface = None
    if kept['surface'] is not None:
        from machinome.material import SurfaceMaterial
        fields = dict(kept['surface'])
        surface = SurfaceMaterial(fields.pop('name'), **fields)
    entry = _kept[key] = (surface, kept['object'], kept['reports'])
    return entry, True


def _select(inventory, name):
    """The node's object among the file's `inventory`: (its entry or None,
    the outcome, how many mesh objects render).

    A declared `name` is compared exactly with each object's Blender name
    and found whether or not it renders: `unknown` when the file holds no
    such object, `not_mesh` when it is not a mesh, `part` otherwise.
    Without one, the part is the file's one mesh object whose own render
    switch is on; none is `none` and more than one `several`.
    """
    rendered = [entry for entry in inventory
                if entry['type'] == 'MESH' and entry['renders']]
    if name is not None:
        entry = next((entry for entry in inventory if entry['name'] == name),
                     None)
        if entry is None:
            return None, 'unknown', len(rendered)
        if entry['type'] != 'MESH':
            return entry, 'not_mesh', len(rendered)
        return entry, 'part', len(rendered)
    if len(rendered) == 1:
        return rendered[0], 'part', 1
    return None, ('none' if not rendered else 'several'), len(rendered)


def _command(blender, request):
    """Blender in the background, on one thread, with its factory settings
    and the file's Python disabled, running the worker on `request`.

    One thread makes the same file give the same coordinates on every run:
    on several, Blender varies the last bit of some evaluated coordinates
    from one session to the next. `--disable-autoexec` is Blender's
    default, stated so that no user preference can change it.
    """
    return [blender, '--background', '--threads', '1', '--factory-startup',
            '--disable-autoexec', '--python-exit-code', '1',
            '--python', _WORKER, '--', request]


def _millimetres_per_unit(system, scale):
    """How many millimetres one Blender unit is.

    One Blender unit is `scale` metres whatever the unit system, which
    chooses only how lengths are shown, so `METRIC` and `IMPERIAL` read the
    same way. Blender stores the scale in single precision (0.001 is kept as
    0.0010000000474974513), so the factor is rounded to six significant
    digits, single precision's guaranteed decimal digits: every decimal
    scale of six digits comes back as itself, and a millimetre scene's
    factor is exactly 1. Under `NONE` a length has no unit: the coordinates
    are taken as millimetres as they stand, as an STL's numbers are, and the
    scale, which Blender's own panel disables there, is not read.
    """
    if system == 'NONE':
        return 1.0
    return float(f'{1000 * scale:.6g}')


def _placed(vertices, triangles, matrix, factor):
    """The object's mesh where it sits in the scene, in millimetres.

    `vertices` are float32 coordinates in the object's own frame,
    `triangles` its vertex indices and `matrix` its world matrix, sixteen
    numbers by rows. The coordinates are placed in double precision, then
    scaled by `factor` unless it is 1, so a millimetre file's coordinates
    come through unchanged. A placement that mirrors the object would turn
    its faces inside out; each triangle's winding is then reversed, as
    Blender's own STL export flips the normals.
    """
    matrix = np.asarray(matrix, dtype=np.float64).reshape(4, 4)
    placed = (np.asarray(vertices, dtype=np.float64) @ matrix[:3, :3].T
              + matrix[:3, 3])
    if factor != 1.0:
        placed = placed * factor
    faces = np.asarray(triangles, dtype=np.int64)
    if np.linalg.det(matrix[:3, :3]) < 0:
        faces = faces[:, ::-1]
    return placed, faces


#: The arrays of an object read at rest: the name in its record, the file's
#: ending, the kind of number and the shape.
_AT_REST = (('vertices', 'rest.f32', '<f4', (-1, 3)),
            ('triangles', 'rest.i32', '<i4', (-1, 3)),
            ('normals', 'normals.f32', '<f4', (-1, 3, 3)),
            ('counts', 'counts.i32', '<i4', (-1,)),
            ('indices', 'groups.i32', '<i4', (-1,)),
            ('weights', 'weights.f32', '<f4', (-1,)))


def _turned(normals, matrix):
    """The directions of the corners of each triangle where the object sits
    in the scene: by the inverse transpose of its world `matrix`, which
    keeps them square to a stretched surface, and in the order `_placed`
    gives the corners. Their lengths are not kept."""
    linear = np.asarray(matrix, dtype=np.float64).reshape(4, 4)[:3, :3]
    turned = np.asarray(normals, dtype=np.float64) @ np.linalg.inv(linear)
    return turned[:, ::-1] if np.linalg.det(linear) < 0 else turned


def _influences(rest):
    """What moves the vertices of an object read at rest: three arrays, the
    vertex, the place of the bone among the armature's and the weight, one
    entry for each weight above zero in the group of a bone that deforms."""
    places = {bone['name']: k for k, bone in enumerate(rest['bones'])
              if bone['deform']}
    # A weight in a group the object no longer has moves nothing: the last
    # place answers for it.
    bones = np.array([places.get(name, -1) for name in rest['groups']] + [-1])
    vertex = np.repeat(np.arange(len(rest['vertices'])), rest['counts'])
    bone = bones[np.minimum(rest['indices'], len(rest['groups']))]
    weight = rest['weights']
    moves = (bone >= 0) & (weight > 0)
    return vertex[moves], bone[moves], weight[moves]


def _open_edges(mesh):
    """Edges belonging to exactly one face: the holes in the surface."""
    return len(trimesh.grouping.group_rows(mesh.edges_sorted, require_count=1))


def _point(values):
    return '(' + ', '.join(
        f'{float(value):.3f}'.replace('-0.000', '0.000')
        for value in values) + ')'


class BlenderNode(ExternalSourceIdentity, LeafNode):
    """A part that is one mesh object of a committed Blender file.

    Declare the file with `blend_source`, relative to the directory of the
    module defining the subclass, and, when the file holds more than one
    part, the object with `blend_object`, its name exactly as Blender shows
    it::

        class Wing(BlenderNode):

            blend_source = 'single.blend'

        class Top(BlenderNode):

            blend_source = 'trio.blend'
            blend_object = 'Centre  •  block'

    Without `blend_object`, the part is the file's one mesh object whose
    render switch is on; a file holding none or several fails with its
    inventory, one line per object. The part is the object as Blender
    evaluates it for the viewport, its modifiers applied at their viewport
    settings, at the file's current frame, where the object sits in the
    scene, Z up, in millimetres through the scene's unit scale. Correct it
    by implementing `adjust(self, mesh)`; admit a mesh known not to be a
    closed solid with `require_watertight = False`.

    The node's geometry is its own artifact, produced from the file only
    when it is stale: Blender, found as `blender` on PATH, runs then and
    never otherwise. The stale parts of one file built together share one
    run of Blender, which reads every mesh object that renders; a part
    naming an object that does not render may need one more. The `.blend`
    and the declaring module, with the project modules it imports, are its
    tracked sources.

    Declared in a `FigureNode`, the same class is a part of a figure: the
    object as it stands with its skeleton at the rest position, bent by the
    bones the figure turns. Its place decides it, and nothing in the class
    does.
    """

    #: The committed `.blend`, relative to the wrapper module's directory.
    blend_source = None

    #: The name of the object that is the part, compared exactly with its
    #: Blender name. None means the file holds exactly one mesh object that
    #: renders, and that object is the part.
    blend_object = None

    #: Whether the mesh must be a closed solid to be admitted. Governs
    #: admission only: it never alters geometry, and it is not a
    #: constructor parameter, so it stays out of artifact identity.
    require_watertight = True

    #: A part read by another program belongs to no modelling library, so
    #: render() returns the node itself and there is no namespace to
    #: validate.
    namespace = None

    #: What the node type reads of the file, folded into both artifacts'
    #: records: a part whose artifacts were recorded without it is stale,
    #: so a part built before the surface was read is read once more. A
    #: change to what is read changes it.
    source_recipe = 'machinome.node.blender: the mesh and the surface, 1'

    #: Set only by the `color` setter below, and only for a non-None
    #: assignment, as the STEP node's: the property must tell "never
    #: assigned" apart from "assigned None".
    _declared_color = None

    def __init__(self, *args, **kwargs):
        module = sys.modules[self.__class__.__module__]
        wrapper = os.path.realpath(module.__file__)
        self.blend_source = require_source_file(self.__class__, 'blend_source',
                                                self.blend_source)

        super().__init__(*args, **kwargs)

        # The wrapper module joins the tracked set, as an StlNode's does:
        # `blend_object` and `adjust` live there and decide the part just as
        # much as the file does. The closure is transitive, so a constant
        # the hook imports is tracked too. The `.blend` itself is digested
        # whole; anything it links from elsewhere is not tracked.
        self.files.update(source_closure(wrapper))

    def get_source_file(self):
        return self.blend_source

    def render(self):
        return self

    def kept_artifacts(self):
        return (self._kept_file(),)

    def materialize(self, _):
        # Both artifacts are this node's own, each produced only when it
        # is stale (`publish_artifact` asks), so a part prepared with both
        # current runs no Blender. The first of them written takes the
        # file's reading, makes and admits the mesh and judges the
        # surface, so a refusal publishes neither. The kept surface goes
        # first: a current STL always has beside it the surface of its own
        # reading, and a preparation that dies between the two leaves the
        # STL stale.
        #
        # A part of a figure keeps the file its figure bends in place of
        # the STL, judged on every build and published first: the surface's
        # own currency brings it back.
        made = []

        def reading():
            if not made:
                result, mesh = (self._materialized_mesh() if self.rigid
                                else self._mesh_at_rest())
                surface, reports = _surface_of(
                    result['slots'], result['materials'],
                    result['principled'], result['blender'])
                made.append((mesh, json.dumps(
                    {'object': result['object'], 'surface': surface,
                     'reports': reports}, sort_keys=True)))
            return made[0]

        def write_kept(temporary):
            text = reading()[1]
            with open(temporary, 'w') as stream:
                stream.write(text)

        if not self.rigid:
            publish_skin(self, lambda: reading()[0], lambda header:
                         self._require_closed(header['open_edges'],
                                              header['object']))
            self.publish_artifact(self._kept_file(), write_kept)
            return
        self.publish_artifact(self._kept_file(), write_kept)
        self.publish_artifact(
            self.stl_file,
            lambda temporary: reading()[0].export(temporary,
                                                  file_type='stl'))

    def present(self, rendered):
        return (super().present(rendered) if self.rigid
                else present_posed(self))

    def base_mesh(self):
        return super().base_mesh() if self.rigid else posed_mesh(self)

    #: A subclass that declares its own `color` shadows this property with
    #: a plain class attribute, so it is never invoked and nothing kept is
    #: read for it. This descriptor is reached only by a subclass that
    #: leaves `color` undeclared.
    @property
    def color(self):
        if self._declared_color is not None:
            return self._declared_color
        # Before the node base's constructor has named the artifacts, as
        # when a subclass assigns its colour first, nothing is kept yet.
        basepath = vars(self).get('basepath')
        if basepath is None:
            return None
        found = _kept_surface(self._kept_file())
        if found is None:
            return None
        (surface, name, reports), new = found
        if new:
            for report in reports:
                logger.warning(f'{self.name}: {name!r} in '
                               f'{self.blend_source}: {report}')
        return surface

    @color.setter
    def color(self, value):
        # Only a non-None assignment is a declaration: the framework's own
        # initialisation, or a subclass writing `self.color = None`, must
        # not hide the file's surface.
        if value is not None:
            self._declared_color = value

    def _kept_file(self):
        """Where the surface read with the mesh is kept, beside the STL."""
        return f'{self.basepath}.surface.json'

    ##############################################
    # Materialization

    def _materialized_mesh(self):
        """The reading and the geometry this node's artifact holds: the
        object Blender evaluated, placed, in millimetres, corrected by
        `adjust`, admitted by the gate."""
        result, vertices, triangles = self._evaluated()
        factor = _millimetres_per_unit(result['unit_system'],
                                       result['scale_length'])
        placed, faces = _placed(vertices, triangles, result['matrix'],
                                factor)
        mesh = trimesh.Trimesh(placed, faces)

        adjust = getattr(self, 'adjust', None)
        if adjust is not None:
            mesh = adjust(mesh)

        self._require_admissible(mesh, result['object'])

        return result, mesh

    def _mesh_at_rest(self):
        """The reading and the geometry a part of a figure keeps: the object
        with its skeleton at the rest position, placed, in millimetres, with
        the weights that move each vertex."""
        result, _, _ = self._evaluated()
        name, rest = result['object'], result['at_rest']
        influences = self._require_bending(name, rest)

        factor = _millimetres_per_unit(result['unit_system'],
                                       result['scale_length'])
        placed, faces = _placed(rest['vertices'], rest['triangles'],
                                rest['matrix'], factor)
        heads, _ = _placed([bone['head'] for bone in rest['bones']], [],
                           rest['armature_matrix'], factor)
        bones = [(bone['name'], head, bone['parent'])
                 for bone, head in zip(rest['bones'], heads)]
        return result, make_skin(
            name, rest['armature'], bones, placed, influences, faces,
            _turned(rest['normals'], rest['matrix']))

    def _evaluated(self):
        """This node's object as Blender read it, judged: (result, vertices,
        triangles), the arrays as Blender wrote them, float32 coordinates in
        the object's frame and int32 indices.

        The file's reading is this process's when the file is as it was
        read, otherwise one run of Blender's, kept. Python Blender did not
        run refuses the file before anything else is decided; then the
        selection rule picks the object, and an object the reading does not
        hold (a named object that does not render, or one whose reading
        raised) is read by one more run, naming it, kept with the rest.
        """
        source = self.blend_source
        with consumed_source(source, label='Blender file read') as key:
            reading = _readings.get(key)
            if reading is None:
                _forget(key[0])
                reading = self._read(self.blend_object)
                _readings[key] = reading

            result = {**reading['facts'], 'object': self.blend_object,
                      'object_type': None, 'matrix': None, 'vertices': 0,
                      'triangles': 0}
            entry, outcome, rendered = _select(reading['facts']['inventory'],
                                               self.blend_object)
            result.update(outcome=outcome, rendered=rendered)
            if entry is not None:
                result.update(object=entry['name'], object_type=entry['type'])
            self._judge(result)

            name = result['object']
            if name not in reading['objects']:
                more = self._read(name)
                reading['objects'].update(more['objects'])
                reading['at_rest'].update(more['at_rest'])
                reading['unread'] = sorted(
                    (set(reading['unread']) | set(more['unread']))
                    - set(reading['objects']))
            record, vertices, triangles = reading['objects'][name]

        if not record['evaluated']:
            self._judge({**result, 'outcome': 'not_evaluated'})
        result.update(matrix=record['matrix'], vertices=record['vertices'],
                      triangles=record['triangles'],
                      slots=record['materials'],
                      at_rest=reading['at_rest'].get(name))
        if len(triangles) == 0:
            raise ValueError(
                f"{self.name}: {name!r} in {source} evaluates to no "
                'triangles.')
        return result, vertices, triangles

    def _read(self, wanted):
        """Run Blender once on the file, the worker reading `wanted` (an
        object's name, or None) and every mesh object that renders, and
        return the reading: the file's facts, each object read as (its
        record, its vertices, its triangles), the record of each that hangs
        on a skeleton with its arrays at rest, and `unread`. A run that
        fails, writes no result or does not finish raises, and nothing of
        it is kept."""
        blender = shutil.which('blender')
        if blender is None:
            raise RuntimeError(
                f"{self.name}: its part is read from {self.blend_source} by "
                "Blender, and no 'blender' command was found on PATH. Install "
                'Blender (this node is measured with Blender 4.0.2) and put '
                "its 'blender' command on PATH.")

        with tempfile.TemporaryDirectory(prefix='machinome-blender-') as work:
            request = os.path.join(work, 'request.json')
            with open(request, 'w') as stream:
                json.dump({'source': self.blend_source,
                           'object': wanted,
                           'output': work}, stream)
            try:
                completed = subprocess.run(
                    _command(blender, request), cwd=work, capture_output=True,
                    text=True, errors='replace', timeout=_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                raise RuntimeError(
                    f'{self.name}: Blender did not finish reading '
                    f'{self.blend_source} within {_TIMEOUT_SECONDS:g} '
                    'seconds and was stopped.') from None

            written = os.path.join(work, 'result.json')
            if completed.returncode != 0 or not os.path.isfile(written):
                output = '\n'.join(
                    tail.strip() for tail in (
                        completed.stderr[-_OUTPUT_TAIL:],
                        completed.stdout[-_OUTPUT_TAIL:])
                    if tail.strip())
                raise RuntimeError(
                    f'{self.name}: Blender could not read {self.blend_source} '
                    f'(exit status {completed.returncode}). Its last '
                    f'output:\n{output}')

            with open(written) as stream:
                result = json.load(stream)

            # The arrays are read before the directory goes.
            objects, at_rest = {}, result['at_rest']
            for k, record in enumerate(result['objects']):
                vertices = triangles = None
                if record['evaluated']:
                    vertices = np.fromfile(os.path.join(work, f'{k}.f32'),
                                           dtype='<f4').reshape(-1, 3)
                    triangles = np.fromfile(os.path.join(work, f'{k}.i32'),
                                            dtype='<i4').reshape(-1, 3)
                objects[record['name']] = (record, vertices, triangles)
                rest = at_rest.get(record['name'], {'error': None})
                if 'error' not in rest:
                    for key, ending, kind, shape in _AT_REST:
                        rest[key] = np.fromfile(
                            os.path.join(work, f'{k}.{ending}'),
                            dtype=kind).reshape(shape)

        facts = {key: result[key] for key in (
            'blender', 'unit_system', 'scale_length', 'python_not_run',
            'python_report', 'inventory', 'materials', 'principled')}
        return {'facts': facts, 'objects': objects, 'at_rest': at_rest,
                'unread': list(result['unread'])}

    def _judge(self, result):
        """Refuse what Blender read and the selection found unless it is one
        mesh object Blender evaluated in full, every refusal in one voice and
        before anything is published.

        Python Blender did not run is judged first, whatever the selection
        found: a script registered to run when the file opens, or a driver
        whose expression only Python evaluates, which Blender then evaluates
        as if it gave nothing, silently changing the part.
        """
        source = self.blend_source
        if result['python_not_run']:
            raise ValueError(
                f'{self.name}: {source} carries Python that Blender did not '
                f"run (Blender reports {result['python_report']}), so the part "
                'could differ from what Blender shows its author. BlenderNode '
                "never runs a file's Python: remove the script, or rewrite "
                'the driver as an expression Blender evaluates without '
                'Python, and save the file.')

        outcome = result['outcome']
        if outcome == 'part':
            return None
        name = result['object']
        declare = ("Declare blend_object = '<name>' naming one object of "
                   'this inventory:\n')
        if outcome == 'several':
            raise ValueError(
                f"{self.name}: {source} holds {result['rendered']} mesh "
                f'objects that render, so {self.name} must say which one it '
                f'is. {declare}{self._inventory(result)}')
        if outcome == 'none':
            raise ValueError(
                f'{self.name}: {source} holds no mesh object that renders. '
                f'{declare}{self._inventory(result)}')
        if outcome == 'unknown':
            raise ValueError(
                f'{self.name}: {source} has no object named {name!r}. '
                f'{declare}{self._inventory(result)}')
        if outcome == 'not_mesh':
            raise ValueError(
                f"{self.name}: {name!r} in {source} is a "
                f"{result['object_type']} object, not a mesh; BlenderNode "
                'reads mesh objects only. Convert it to a mesh in Blender, or '
                'name a mesh object of this inventory:\n'
                f'{self._inventory(result)}')
        if outcome == 'not_evaluated':
            raise ValueError(
                f'{self.name}: {name!r} in {source} is disabled in the '
                "viewport (its own switch, its collection's, or its "
                'collection excluded from the view layer), so Blender does '
                'not evaluate its modifiers. Enable it in the viewport and '
                'save the file.')
        raise ValueError(f'{self.name}: {source}: unknown outcome {outcome!r}')

    def _inventory(self, result):
        """The file, described: every object of its scene, by name, with its
        type, whether it renders, its modifiers in stack order and, for a
        mesh, its world bounds in millimetres. The author learns what to
        declare from the failure itself."""
        factor = _millimetres_per_unit(result['unit_system'],
                                       result['scale_length'])
        lines = []
        for entry in sorted(result['inventory'], key=lambda e: e['name']):
            fields = [entry['type'],
                      'renders' if entry['renders'] else 'does not render',
                      ('modifiers ' + ', '.join(entry['modifiers'])
                       if entry['modifiers'] else 'no modifiers')]
            if entry['bounds'] is not None:
                low, high = (np.asarray(corner, dtype=np.float64) * factor
                             for corner in entry['bounds'])
                fields.append(f'bounds {_point(low)}..{_point(high)}')
            lines.append(f"  {entry['name']!r}: " + '; '.join(fields))
        return '\n'.join(lines)

    def _require_admissible(self, mesh, name):
        """The watertight gate, the STL leaf's: judged on the final mesh,
        after `adjust`, so a hook cannot smuggle a defect past it."""
        if mesh.is_watertight or not self.require_watertight:
            return

        raise self._not_watertight(_open_edges(mesh), name)

    def _require_closed(self, open_edges, name):
        """The same gate for a part of a figure, whose file counts the open
        edges of its mesh at rest."""
        if open_edges and self.require_watertight:
            raise self._not_watertight(open_edges, name)

    def _not_watertight(self, open_edges, name):
        return ValueError(
            f'{self.name}: {name!r} in {self.blend_source} is not watertight '
            f'-- {open_edges} open edges leave the surface unclosed, '
            'so the mesh encloses no solid. Repair the mesh, or declare '
            f'`require_watertight = False` on {self.__class__.__name__} to '
            'admit it knowingly.')

    def _require_bending(self, name, rest):
        """What moves each vertex of the object `name`, read at rest
        (`_influences`), when a figure bends it as Blender does: by the
        weighted mean of its bones. Every setting that bends it otherwise is
        refused, naming it and what to change in Blender."""
        where = f'{self.name}: {name!r} in {self.blend_source}'
        if rest is not None and 'error' in rest:
            raise ValueError(
                f'{where} could not be read with its armature at the rest '
                f"position ({rest['error']}).")
        modifiers = [] if rest is None else [
            modifier for modifier in rest['modifiers'] if modifier['viewport']]
        armatures = [modifier for modifier in modifiers
                     if modifier['type'] == 'ARMATURE'
                     and modifier['armature'] is not None]
        if not armatures:
            raise ValueError(
                f'{where} has no Armature modifier that is shown in the '
                'viewport and names an armature, so no bone moves it. In '
                "Blender, attach the object to the figure's skeleton and "
                'save the file.')
        if len(armatures) > 1:
            raise ValueError(
                f'{where} has {len(armatures)} Armature modifiers shown in '
                'the viewport '
                f"({_quoted(modifier['name'] for modifier in armatures)}), "
                'and a part of a figure bends by one. Remove the others in '
                'Blender and save the file.')
        armature, = armatures
        after = modifiers[modifiers.index(armature) + 1:]
        if after:
            raise ValueError(
                f'{where} has {_quoted(one["name"] for one in after)} after '
                f"its Armature modifier {armature['name']!r}: Blender applies "
                'it to the bent body, and a figure bends the body it has at '
                'rest. Move the Armature modifier below it, to be the last, '
                'and save the file.')
        for unlike, setting, change in (
                (armature['preserve_volume'], 'Preserve Volume on',
                 'Switch it off'),
                (armature['multi_modifier'], 'Multi Modifier on',
                 'Switch it off'),
                (armature['vertex_group'],
                 f"the Vertex Group {armature['vertex_group']!r}",
                 'Clear it'),
                (not armature['vertex_groups'], 'Vertex Groups off',
                 'Switch it on')):
            if unlike:
                raise ValueError(
                    f"{where}: its Armature modifier {armature['name']!r} has "
                    f'{setting}, which bends the object otherwise than a '
                    f'figure does, by the weighted mean of its bones. '
                    f'{change} in Blender and save the file.')

        vertex, bone, weight = _influences(rest)
        for k in np.unique(bone):
            moving = rest['bones'][k]
            if moving['segments'] > 1 or moving['envelope_multiply']:
                setting, change = (
                    (f"{moving['segments']} segments", 'Give it one segment')
                    if moving['segments'] > 1 else
                    ('Envelope Multiply on', 'Switch it off'))
                raise ValueError(
                    f"{where} is moved by the bone {moving['name']!r} of "
                    f"{rest['armature']!r}, which has {setting} and so bends "
                    'the object otherwise than a figure does, by the weighted '
                    f'mean of its bones. {change} in Blender and save the '
                    'file.')
        unmoved = len(rest['vertices']) - len(np.unique(vertex))
        if unmoved:
            raise ValueError(
                f'{where} has {unmoved} vertices with no bone: none has a '
                f"weight above zero for a bone of {rest['armature']!r} that "
                'deforms, so they would stay while the body leaves. Give them '
                'weights in Blender and save the file.')
        return vertex, bone, weight


class Bone(FigureBone):
    """A bone of a figure's skeleton, declared by its name in Blender.

    Written in the class body of a `FigureNode`, under any attribute;
    `name` is compared exactly::

        class Worker(FigureNode):
            forearm = Bone('lower_arm.L')

    In the figure, `self.forearm` is that figure's own bone.

    `rotate(angle, axis)` turns it, in the figure's `simulate()` and nowhere
    else, by `angle` degrees about `axis`, a direction in the figure's frame
    as the figure stands at rest, by the right-hand rule, through the bone's
    head, and returns the bone. The bones attached to it follow. Several
    turns apply in the order several `rotate` calls turn a part, and `angle`
    takes what a part's does. A turn is stated anew at each `simulate()`.

    `mesh` is the piece of the posed body the bone carries, for a test: the
    triangles of all the figure's parts whose weight is largest on this bone,
    closed where they are cut from the rest, in world coordinates, a fresh
    mesh at every reading.
    """


class FigureNode(Figure):
    """A person, or another body, shown beside a machine and moved by the
    bones of a Blender file.

    Each of its parts is a `BlenderNode` over an object of one file, all of
    them hanging on one armature, and its bones are declared by the names
    they have in Blender::

        class Body(BlenderNode):
            blend_source = 'worker.blend'
            blend_object = 'Body'

        class Shirt(BlenderNode):
            blend_source = 'worker.blend'
            blend_object = 'Shirt'

        class Worker(FigureNode):
            lift = RotationalPort()

            body = Body()
            shirt = Shirt()

            arm = Bone('upper_arm.L')

            def simulate(self):
                self.arm.rotate(-self.lift.value, (0, 1, 0))

    A figure is declared, placed, coloured, put on a layer and given ports
    as an assembly is, and it is no part of the machine: none of it is a
    piece to make, and the checks a test makes over a whole machine pass it
    by.

    It stands as its objects stand in Blender with the armature at its rest
    position, whatever pose the file is saved in, and bends by the turns its
    own `simulate()` gives its bones. The mesh of one of its parts is that
    part as it is posed; the mesh of a bone, the piece of the body it
    carries.
    """


holds(FigureNode, BlenderNode, lambda part: part.blend_object)
