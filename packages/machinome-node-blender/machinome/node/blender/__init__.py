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
  full;
- `machinome.node.blender.worker`: the script Blender's own Python runs,
  which reads the file through Blender's API and is never imported here.

The rules are the STL leaf's where they can be: the part is a mesh, it is
admitted only when it is a closed solid unless the node declares
`require_watertight = False`, and corrections are code, in an
`adjust(self, mesh)` hook.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import trimesh

from machinome.node.leaf import LeafNode
from machinome.node.sources import (require_source_file, source_closure,
                                    ExternalSourceIdentity)
from machinome.source_generation import consumed_source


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
#: objects read with their arrays, and the names of those whose reading
#: raised. Only a run that succeeded is kept.
_readings = {}


def _forget(path):
    for key in [key for key in _readings if key[0] == path]:
        del _readings[key]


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

    def materialize(self, _):
        # The artifact is this node's own, produced only when it is stale
        # (`publish_artifact` asks); Blender runs inside `write`, so a
        # failure publishes nothing.
        self.publish_artifact(
            self.stl_file,
            lambda temporary: self._materialized_mesh().export(
                temporary, file_type='stl'))

    ##############################################
    # Materialization

    def _materialized_mesh(self):
        """The geometry this node's artifact holds: the object Blender
        evaluated, placed, in millimetres, corrected by `adjust`, admitted
        by the gate."""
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

        return mesh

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
                reading['unread'] = sorted(
                    (set(reading['unread']) | set(more['unread']))
                    - set(reading['objects']))
            record, vertices, triangles = reading['objects'][name]

        if not record['evaluated']:
            self._judge({**result, 'outcome': 'not_evaluated'})
        result.update(matrix=record['matrix'], vertices=record['vertices'],
                      triangles=record['triangles'])
        if len(triangles) == 0:
            raise ValueError(
                f"{self.name}: {name!r} in {source} evaluates to no "
                'triangles.')
        return result, vertices, triangles

    def _read(self, wanted):
        """Run Blender once on the file, the worker reading `wanted` (an
        object's name, or None) and every mesh object that renders, and
        return the reading: the file's facts, each object read as (its
        record, its vertices, its triangles), and `unread`. A run that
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
            objects = {}
            for k, record in enumerate(result['objects']):
                vertices = triangles = None
                if record['evaluated']:
                    vertices = np.fromfile(os.path.join(work, f'{k}.f32'),
                                           dtype='<f4').reshape(-1, 3)
                    triangles = np.fromfile(os.path.join(work, f'{k}.i32'),
                                            dtype='<i4').reshape(-1, 3)
                objects[record['name']] = (record, vertices, triangles)

        facts = {key: result[key] for key in (
            'blender', 'unit_system', 'scale_length', 'python_not_run',
            'python_report', 'inventory')}
        return {'facts': facts, 'objects': objects,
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

        raise ValueError(
            f'{self.name}: {name!r} in {self.blend_source} is not watertight '
            f'-- {_open_edges(mesh)} open edges leave the surface unclosed, '
            'so the mesh encloses no solid. Repair the mesh, or declare '
            f'`require_watertight = False` on {self.__class__.__name__} to '
            'admit it knowingly.')
