# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The project's parts, one class per part, each one object of a `.blend`.

`Wing` and `Top` are the two declarations of the approved interface: a
file holding one object that renders needs no `blend_object`, and a file
of several parts names one by its Blender name. The others are one case
each of `tests/test_blender_node.py`. The wrapper module is a tracked
source of every node here, so editing a declaration or an `adjust` makes
the part stale as an edit to the `.blend` would.
"""

from machinome.node.assembly import AssemblyNode
from machinome.node.blender import BlenderNode

#: A reflection across the XZ plane: y becomes -y.
MIRROR_Y = [[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


class Wing(BlenderNode):
    """A file whose one rendered object is the part: a panel shaped with a
    subdivision, a solidify and a boolean whose cutter does not render."""

    blend_source = 'single.blend'


class Top(BlenderNode):
    """One part of a file of several, named as Blender names it."""

    blend_source = 'trio.blend'
    blend_object = 'Centre  •  block'


class Front(BlenderNode):
    blend_source = 'trio.blend'
    blend_object = 'Front  •  block'


class Rear(BlenderNode):
    blend_source = 'trio.blend'
    blend_object = 'Rear  •  block'


class Unselected(BlenderNode):
    """Three rendered objects and no `blend_object`: the error is the
    inventory."""

    blend_source = 'trio.blend'


class Cutter(BlenderNode):
    """A named mesh object that does not render is still the part."""

    blend_source = 'trio.blend'
    blend_object = 'Cutter'


class Unknown(BlenderNode):
    blend_source = 'trio.blend'
    blend_object = 'Roof'


class Rail(BlenderNode):
    """A curve: the node reads mesh objects only."""

    blend_source = 'trio.blend'
    blend_object = 'Guide'


class Block(BlenderNode):
    """A 20 mm cube in a millimetre scene, at the origin, named though it
    does not render."""

    blend_source = 'nothing.blend'
    blend_object = 'Cube'


class Metres(BlenderNode):
    blend_source = 'metres.blend'


class Feet(BlenderNode):
    blend_source = 'imperial.blend'


class Unitless(BlenderNode):
    blend_source = 'unitless.blend'


class Mirrored(BlenderNode):
    blend_source = 'mirrored.blend'


class Sheet(BlenderNode):
    """A plane: open, so refused by the watertight gate."""

    blend_source = 'open.blend'


class AdmittedSheet(BlenderNode):
    """The same plane, admitted knowingly."""

    blend_source = 'open.blend'
    require_watertight = False


class Nothing(BlenderNode):
    """A mesh object with no geometry."""

    blend_source = 'empty.blend'


class Hidden(BlenderNode):
    """A cube disabled in the viewport, whose subdivision Blender does not
    evaluate."""

    blend_source = 'hidden.blend'


class Unrendered(BlenderNode):
    """A file whose one mesh object does not render, and no
    `blend_object`."""

    blend_source = 'nothing.blend'


class Edited(BlenderNode):
    """A master a test rewrites larger."""

    blend_source = 'edited.blend'


class Scripted(BlenderNode):
    """A file carrying a script registered to run when it opens."""

    blend_source = 'with_script.blend'


class Driven(BlenderNode):
    """A subdivision level driven by an expression only Python evaluates."""

    blend_source = 'driven.blend'


class SimplyDriven(BlenderNode):
    """A subdivision level driven by an expression Blender evaluates
    without Python."""

    blend_source = 'simple_driven.blend'


class MirroredWing(Wing):
    """A correction in code: the panel mirrored across Y."""

    def adjust(self, mesh):
        return mesh.copy().apply_transform(MIRROR_Y)


class Placeholder(BlenderNode):
    """A file of any bytes, which the tests without Blender write: enough to
    be admitted, never read by a real Blender."""

    blend_source = 'placeholder.blend'


class Undeclared(BlenderNode):
    """A subclass that forgot to say which file it is."""


class Absent(BlenderNode):
    blend_source = 'no-such-master.blend'


class Directory(BlenderNode):
    """A declared source that resolves to a directory, which
    `tests/test_blender_node.py` creates and removes."""

    blend_source = 'a_directory'


class Escaping(BlenderNode):
    """A file above the fixtures' project root (`tests/`, by
    `tests/pyproject.toml`): the repository's own `pyproject.toml`, which
    exists."""

    blend_source = '../../pyproject.toml'


class Shelf(AssemblyNode):
    """Two parts of one file, assembled."""

    front = Front()
    rear = Rear()


class Trio(AssemblyNode):
    """The three rendered parts of one file, built together."""

    front = Front()
    top = Top()
    rear = Rear()


class Panel(BlenderNode):
    """One class for every part of a file, the object chosen per instance:
    the constructor takes the object's name, sets it as `blend_object` and
    passes it on as a build parameter, so each name is its own artifact."""

    blend_source = 'trio.blend'

    def __init__(self, name, *args, **kwargs):
        self.blend_object = name
        super().__init__(name, *args, **kwargs)


class PlaceholderFront(BlenderNode):
    """The parts of `placeholder.blend` as a stand-in `blender` describes
    it, for the tests of one run shared by a file's parts without
    Blender."""

    blend_source = 'placeholder.blend'
    blend_object = 'Front  •  block'


class PlaceholderCentre(BlenderNode):
    blend_source = 'placeholder.blend'
    blend_object = 'Centre  •  block'


class PlaceholderRear(BlenderNode):
    blend_source = 'placeholder.blend'
    blend_object = 'Rear  •  block'


class PlaceholderCutter(BlenderNode):
    """A mesh the stand-in's file holds that does not render."""

    blend_source = 'placeholder.blend'
    blend_object = 'Cutter'


class PlaceholderShelf(AssemblyNode):
    """The three rendered parts of `placeholder.blend`, built together."""

    front = PlaceholderFront()
    centre = PlaceholderCentre()
    rear = PlaceholderRear()
