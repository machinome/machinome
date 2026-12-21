# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The parts of `surfaces.blend` and `painted.blend`, one class per object,
for `tests/test_blender_surface.py` (OpenSpec change
`read-a-blend-parts-surface`, design Decision 8).

Each class names one object of `surfaces.blend` by its Blender name; the
`Painted` subclasses write something about their surface in Python, each
one way; `Showcase` is an assembly painted over a part whose object has a
material and one whose object has none; `Repainted` is the one cube of
`painted.blend`, whose material a test saves with another colour.
"""

from machinome.material import Color, Material, SurfaceMaterial
from machinome.math import when
from machinome.motion.ports import SignalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.blender import BlenderNode
from machinome.simulation import Driver

#: What Python writes in the file's place.
BRIGHT = Color('#e1e5de')
CHROME = SurfaceMaterial('chrome', base_color='#e0e5e6', metallic=1,
                         roughness=0.14)
#: An opaque material and a clear one, declared beneath.
STEEL = Material('steel', density_kg_m3=7850, base_color='#8a8d8f',
                 metallic=1, roughness=0.4)
CLEAR_GLASS = Material('glass', base_color='#eef3f2', transmission_weight=1)
#: An assembly's paint.
PAINT = SurfaceMaterial('body paint', base_color='#20242a', roughness=0.3)


class Surface(BlenderNode):
    blend_source = 'surfaces.blend'


class Painted(Surface):
    blend_object = 'Painted'


class EveryInput(Surface):
    blend_object = 'Every input'


class Glass(Surface):
    blend_object = 'Glass'


class NoNodes(Surface):
    blend_object = 'No nodes'


class PastTheSlot(Surface):
    blend_object = 'Past the slot'


class ObjectSlot(Surface):
    blend_object = 'Object slot'


class Rerouted(Surface):
    blend_object = 'Rerouted'


class Outside(Surface):
    blend_object = 'Outside'


class DisabledInput(Surface):
    blend_object = 'Disabled input'


class Textured(Surface):
    blend_object = 'Textured'


class NormalMapped(Surface):
    blend_object = 'Normal mapped'


class Mixed(Surface):
    blend_object = 'Mixed'


class NothingOnTheSurface(Surface):
    blend_object = 'Nothing on the surface'


class MutedLink(Surface):
    blend_object = 'Muted link'


class MutedNode(Surface):
    blend_object = 'Muted node'


class CyclesOnly(Surface):
    blend_object = 'Cycles only'


class TwoOutputs(Surface):
    blend_object = 'Two outputs'


class TwoMaterials(Surface):
    blend_object = 'Two materials'


class UnusedSlot(Surface):
    blend_object = 'Unused slot'


class SameTwice(Surface):
    blend_object = 'Same twice'


class HalfEmpty(Surface):
    blend_object = 'Half empty'


class Cut(Surface):
    blend_object = 'Cut'


class EmptySlot(Surface):
    blend_object = 'Empty slot'


class Bare(Surface):
    blend_object = 'Bare'


class Bright(Surface):
    blend_object = 'Bright'


class OverOne(Surface):
    blend_object = 'Over one'


class BodyColoured(Painted):
    """A colour written in the class body."""
    color = BRIGHT


class BodyString(Painted):
    """A colour string written in the class body, deprecated."""
    color = '#e1e5de'


class Uncoloured(Painted):
    """No surface, written as None in the class body."""
    color = None


class AssignedColour(Painted):
    """A colour assigned before the node is made, as the car's panels
    assign theirs."""

    def __init__(self, *args, **kwargs):
        self.color = BRIGHT
        super().__init__(*args, **kwargs)


class Early(Painted):
    """Reads its colour before the node base's constructor has named its
    artifacts."""

    def __init__(self, *args, **kwargs):
        self.seen = self.color
        super().__init__(*args, **kwargs)


class NoneAssigned(Painted):
    """None assigned, which is no declaration."""

    def __init__(self, *args, **kwargs):
        self.color = None
        super().__init__(*args, **kwargs)
        self.color = None


class Chosen(Painted):
    """A colour computed by a property, chosen by state."""
    live = SignalPort()

    @property
    def color(self):
        return when(self.live.value > 0.5, CHROME, BRIGHT)


class Chromed(Painted):
    """A surface declared under a name of its own."""
    finish = CHROME


class PaintedOnSteel(Painted):
    material = STEEL


class PaintedOnGlass(Painted):
    material = CLEAR_GLASS


class GlassOnSteel(Glass):
    """The file's glass over a declared opaque material."""
    material = STEEL


class Lamp(AssemblyNode):
    switch = Driver(default=0.0, range=(0.0, 1.0))
    shade = Chosen()

    switch.drives(shade.live)


class Showcase(AssemblyNode):
    """Painted over a part whose object has a material and one whose
    object has none."""
    surface = PAINT
    painted = Painted()
    bare = Bare()


class Repainted(BlenderNode):
    """The cube of `painted.blend`, whose material a test saves again."""
    blend_source = 'painted.blend'


class OutsideColoured(Outside):
    """A part whose file's material would be said, its colour written in
    Python."""
    color = BRIGHT


class PlaceholderLacquered(BlenderNode):
    """The parts of `placeholder.blend` as the surface stand-in `blender`
    of `tests/test_blender_surface.py` describes it."""
    blend_source = 'placeholder.blend'
    blend_object = 'Lacquered'


class PlaceholderPlain(BlenderNode):
    blend_source = 'placeholder.blend'
    blend_object = 'Plain'


class PlaceholderPair(AssemblyNode):
    lacquered = PlaceholderLacquered()
    plain = PlaceholderPlain()


class PlaceholderOne(AssemblyNode):
    lacquered = PlaceholderLacquered()
