# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The kernel's moved spellings stay in their blocks (OpenSpec change
`run-on-ocp-8`, capabilities `brep-engine` and `step-import`).

OCP 8 moved the collection types to `OCP.collections` under their template
names, dropped the `_s` of `TopoDS`'s downcasts, and cannot return
`Bnd_Box.Get()`'s result to Python. The B-rep engine and the STEP module
run on OCP 8.0 as well as on the declared OCP 7.8 by naming each moved
spelling in one marked block, the declared spelling first, and by reading
each box through the block's `_box_limits`: `Bnd_Box.Get` itself on OCP
7.8, OCP 8's six getters otherwise (never the corners, whose upper corner
OCP 7.8 reads from the lower open flags for y and z). CI runs the declared
kernel only, so this gate is what keeps that true there: read from the
source, (a) no moved spelling is named outside its module's block, and (b)
no function reads a `Bnd_Box` it builds with `Get()`; imported, (c) each
name a block binds is the very object the running OCP spells it by, and (d)
each module's box reader gives every limit of a closed box and of a box
open on each side in turn.
"""

import ast
import importlib
import importlib.util
import re
from unittest import TestCase

BEGIN = "# The kernel's moved spellings."
END = "# End of the kernel's moved spellings."

#: A box's readings other than `Get()`: OCP 8's six getters, absent from
#: OCP 7.8, and the corners, whose upper corner OCP 7.8 reads from the
#: lower open flags for y and z, so they differ from `Get()` on an open box.
BOX_READINGS = [r'\bGet[XYZ]M(in|ax)\b', r'\bCorner(Min|Max)\b']

#: For each module: the patterns of the spellings its block alone may name.
MOVED = {
    'machinome.engine.brep': [
        r'\bTopTools_(ListOfShape|IndexedMapOfShape|'
        r'IndexedDataMapOfShapeListOfShape)\b',
        r'\b(List_TopoDS_Shape|IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher|'
        r'IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher)'
        r'\b',
        r'\bTopoDS\.(Solid|Face|Edge|Vertex)(_s)?\b',
        *BOX_READINGS,
    ],
    'machinome.node.step': [
        r'\bTDF_LabelSequence\b',
        r'\bSequence_TDF_Label\b',
        *BOX_READINGS,
    ],
}


def _spelled(module, declared, moved):
    """The object `declared` names in `module` of the running OCP, else the
    one `moved` names in `OCP.collections`."""
    found = getattr(importlib.import_module(module), declared, None)
    if found is not None:
        return found
    return getattr(importlib.import_module('OCP.collections'), moved)


def _downcast(kind):
    topods = importlib.import_module('OCP.TopoDS').TopoDS
    return getattr(topods, f'{kind}_s', None) or getattr(topods, kind)


def _box_get():
    """`Bnd_Box.Get` where the running OCP has no six getters (OCP 7.8),
    else None: the block then defines its own reader, checked by value."""
    bnd_box = importlib.import_module('OCP.Bnd').Bnd_Box
    return None if hasattr(bnd_box, 'GetXMin') else bnd_box.Get


#: For each module: each private name its block binds, and the object the
#: running OCP spells it by.
BOUND = {
    'machinome.engine.brep': {
        '_ShapeList': lambda: _spelled('OCP.TopTools', 'TopTools_ListOfShape',
                                       'List_TopoDS_Shape'),
        '_ShapeMap': lambda: _spelled(
            'OCP.TopTools', 'TopTools_IndexedMapOfShape',
            'IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher'),
        '_EdgeFaceMap': lambda: _spelled(
            'OCP.TopTools', 'TopTools_IndexedDataMapOfShapeListOfShape',
            'IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_'
            'TopTools_ShapeMapHasher'),
        '_to_solid': lambda: _downcast('Solid'),
        '_to_face': lambda: _downcast('Face'),
        '_to_edge': lambda: _downcast('Edge'),
        '_to_vertex': lambda: _downcast('Vertex'),
        '_box_limits': _box_get,
    },
    'machinome.node.step': {
        '_LabelSequence': lambda: _spelled('OCP.TDF', 'TDF_LabelSequence',
                                           'Sequence_TDF_Label'),
        '_box_limits': _box_get,
    },
}


def _open_boxes():
    """A box of two points with a gap, closed and open on each side in
    turn, and whole: the limits every reading of a box must agree on."""
    bnd = importlib.import_module('OCP.Bnd')
    gp = importlib.import_module('OCP.gp')
    infinite = 1e100
    for side in (None, 'Xmin', 'Ymin', 'Zmin', 'Xmax', 'Ymax', 'Zmax'):
        box = bnd.Bnd_Box()
        box.Add(gp.gp_Pnt(1, 2, 3))
        box.Add(gp.gp_Pnt(4, 5, 6))
        box.Enlarge(0.5)
        expected = [0.5, 1.5, 2.5, 4.5, 5.5, 6.5]
        if side:
            getattr(box, 'Open' + side)()
            at = ('Xmin', 'Ymin', 'Zmin', 'Xmax', 'Ymax', 'Zmax').index(side)
            expected[at] = -infinite if at < 3 else infinite
        yield side or 'closed', box, tuple(expected)


def _source(module):
    with open(importlib.util.find_spec(module).origin) as handle:
        return handle.read()


def _block(lines):
    """The 1-based line numbers inside the block, markers included."""
    begins = [n for n, line in enumerate(lines, 1) if line.startswith(BEGIN)]
    ends = [n for n, line in enumerate(lines, 1) if line.startswith(END)]
    if len(begins) != 1 or len(ends) != 1 or ends[0] < begins[0]:
        return None
    return range(begins[0], ends[0] + 1)


class TheMovedSpellingsTest(TestCase):

    def test_each_module_has_one_block(self):
        for module in MOVED:
            with self.subTest(module=module):
                self.assertIsNotNone(
                    _block(_source(module).splitlines()),
                    f'{module} has no single block between {BEGIN!r} and '
                    f'{END!r}')

    def test_no_moved_spelling_is_named_outside_its_block(self):
        for module, patterns in MOVED.items():
            with self.subTest(module=module):
                lines = _source(module).splitlines()
                inside = _block(lines) or range(0)
                outside = [f'{n}: {line.strip()}'
                           for n, line in enumerate(lines, 1)
                           if n not in inside
                           and any(re.search(p, line) for p in patterns)]
                self.assertEqual(outside, [], f'{module} names a moved '
                                 f'spelling outside its block')

    def test_no_function_reads_a_box_it_builds_with_get(self):
        for module in MOVED:
            with self.subTest(module=module):
                tree = ast.parse(_source(module))
                offences = []
                for function in ast.walk(tree):
                    if not isinstance(function, (ast.FunctionDef,
                                                 ast.AsyncFunctionDef)):
                        continue
                    boxes = {target.id
                             for node in ast.walk(function)
                             if isinstance(node, ast.Assign)
                             and isinstance(node.value, ast.Call)
                             and isinstance(node.value.func, ast.Name)
                             and node.value.func.id == 'Bnd_Box'
                             for target in node.targets
                             if isinstance(target, ast.Name)}
                    offences += [
                        f'{function.name}:{node.lineno}'
                        for node in ast.walk(function)
                        if isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == 'Get'
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id in boxes]
                self.assertEqual(offences, [], f'{module} reads a Bnd_Box '
                                 f'with Get(), which OCP 8 cannot return')

    def test_each_bound_name_is_the_running_kernels_spelling(self):
        for module, names in BOUND.items():
            loaded = importlib.import_module(module)
            for name, expected in names.items():
                with self.subTest(module=module, name=name):
                    spelled = expected()
                    if spelled is not None:
                        self.assertIs(getattr(loaded, name), spelled)
                    else:
                        self.assertTrue(callable(getattr(loaded, name)))

    def test_the_box_reader_gives_each_limit_open_or_closed(self):
        for module in BOUND:
            reader = importlib.import_module(module)._box_limits
            for side, box, expected in _open_boxes():
                with self.subTest(module=module, open=side):
                    limits = tuple(reader(box))
                    self.assertEqual(
                        tuple(-1e100 if value < -1e99 else 1e100
                              if value > 1e99 else value
                              for value in limits), expected)
