# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The project's figures: bodies that bend by the bones of a `.blend`.

`Worker` is the declaration the manual teaches: two parts of one file, the
bones it turns, and what it is told through a port. `Posable` turns whatever
bones a test asks, and so stands at each state Blender answered to in
`figure_posed.json`. The figures over `placeholder.blend` read no file a
Blender wrote: `tests/figure_support.py` gives them a reading made by hand.
The others hold one object each of `figure_refused.blend`
(`tests/blend_fixtures.py` describes both files).
"""

from machinome.motion.ports import RotationalPort
from machinome.node.blender import BlenderNode, Bone, FigureNode


class Body(BlenderNode):
    blend_source = 'figure.blend'
    blend_object = 'Body'


class Shirt(BlenderNode):
    blend_source = 'figure.blend'
    blend_object = 'Shirt'


class Worker(FigureNode):
    """A body and its shirt, the arm raised by what the machine says."""

    lift = RotationalPort()

    body = Body()
    shirt = Shirt()

    chest = Bone('chest')
    arm = Bone('arm.L')

    def simulate(self):
        self.arm.rotate(-self.lift.value, (0, 1, 0))


class TurningFigure(FigureNode):
    """A figure that turns the bones a test puts in `_turns`, in order,
    each `(attribute, angle, axis)`."""

    _turns = ()

    def simulate(self):
        for attribute, angle, axis in self._turns:
            getattr(self, attribute).rotate(angle, axis)


class Posable(TurningFigure):
    body = Body()
    shirt = Shirt()

    hip = Bone('hip')
    chest = Bone('chest')
    arm = Bone('arm.L')


class RestingBody(BlenderNode):
    """The same body in the file that holds no pose and no action."""

    blend_source = 'figure_at_rest.blend'
    blend_object = 'Body'


class Resting(TurningFigure):
    body = RestingBody()

    hip = Bone('hip')
    chest = Bone('chest')
    arm = Bone('arm.L')


class OpenLimb(BlenderNode):
    """The open box, admitted knowingly."""

    blend_source = 'figure_refused.blend'
    blend_object = 'Open'
    require_watertight = False


class ClosedLimb(BlenderNode):
    """The open box again, asked to be closed."""

    blend_source = 'figure_refused.blend'
    blend_object = 'Open'


class OpenFigure(FigureNode):
    limb = OpenLimb()


def holding(*names, source='figure_refused.blend', bones=(), **attributes):
    """A figure class of one part for each object of `names`, called
    `first` and `second`, declaring `bones`, attribute by attribute. Each
    part class holds `attributes`."""
    parts = [type(name.title().replace(' ', ''), (BlenderNode,), {
        '__module__': __name__, 'blend_source': source, 'blend_object': name,
        **attributes}) for name in names]

    class Holding(TurningFigure):
        first = parts[0]()
        if len(parts) > 1:
            second = parts[1]()
        for attribute, name in dict(bones).items():
            locals()[attribute] = Bone(name)

    return Holding


class Trunk(BlenderNode):
    """The object `tests/figure_support.py` reads by hand."""

    blend_source = 'placeholder.blend'
    blend_object = 'Trunk'


class Sleeve(BlenderNode):
    """A garment on the same skeleton, by hand too."""

    blend_source = 'placeholder.blend'
    blend_object = 'Sleeve'


class ByHand(TurningFigure):
    """A body and a garment on the bones `tests/figure_support.py` makes."""

    trunk = Trunk()
    sleeve = Sleeve()

    upper = Bone('upper')
    lower = Bone('lower')
    hand = Bone('hand')
    stub = Bone('stub')
