# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A cabin seen through its glass: the scratch model of materials.

The originating project is the Pobeda car (`pobeda-car-1955` in the
catalogue's `engines-reconstruction` repository), whose interior can be
seen only by hiding its glazing (OpenSpec change
`make-a-part-of-a-material`, design Decision 11). This is the probe's
scene (`workflow/ongoing/materials-probes/glass.html`) written as a model:
a painted steel floor and seat seen through a front pane of glass, a
chromed knob, a rear pane behind the seat, a pane under window film, an
assembly painted over one undeclared part and one with its own glass, an
undeclared part, a part with a legacy colour string, and a lamp whose lens
is glass, see-through when off and lit when on.

`Cabin` is posed; `RunningCabin` and `ClockedCabin` are its running and
clocked twins. `RunningCabin` declares one control: its knob rides a
push rod, and a press on it switches the lamp on. The front pane covers
the knob seen from before the cabin, so a press there lands on the pane
(the viewer's companion, design Decision 4).
"""
from solid2 import cube

from machinome.material import Color, Material, SurfaceMaterial
from machinome.math import when
from machinome.motion.joints import Prismatic
from machinome.motion.ports import SignalPort, Time
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Button, Driver, Instruction, State

#: Bare steel: a metal, its colour its own.
STEEL = Material('steel', density_kg_m3=7850, base_color='#8a8d8f',
                 metallic=1, roughness=0.4)
#: Clear glass: near white, as Blender's base colour tints what passes.
GLASS = Material('glass', base_color='#eef3f2', transmission_weight=1)
#: The car's body paint.
PAINT = SurfaceMaterial('body paint', base_color='#5288a4', roughness=0.3)
#: Chrome plate.
CHROME = SurfaceMaterial('chrome', base_color='#e1e5de', metallic=1,
                         roughness=0.05)
#: A window film that lets 0.3 through.
FILM = SurfaceMaterial('window film', base_color='#20242a',
                       transmission_weight=0.3)
#: A lens's surface when dark: it lets everything through.
CLEAR = SurfaceMaterial('clear', base_color='#ffffff',
                        transmission_weight=1)
#: The lens lit.
LIT = Color('#ffe684')
#: The legacy colour string of one part.
LEGACY = '#5b6770'


class Floor(Solid2Node):
    material = STEEL
    surface = PAINT

    def render(self):
        return cube([120, 140, 2], center=True)


class Seat(Solid2Node):
    material = STEEL
    surface = PAINT

    def render(self):
        return cube([50, 30, 24], center=True)


class Knob(Solid2Node):
    material = STEEL
    color = CHROME

    def render(self):
        return cube([8, 8, 8], center=True)


class Pane(Solid2Node):
    material = GLASS

    def render(self):
        return cube([90, 2, 50], center=True)


class FilmPane(Solid2Node):
    material = GLASS
    surface = FILM

    def render(self):
        return cube([2, 60, 40], center=True)


class TrimPanel(Solid2Node):
    """Declares nothing: it shows its assembly's paint."""

    def render(self):
        return cube([2, 40, 20], center=True)


class TrimGlass(Solid2Node):
    """Its own glass, under a painted assembly."""
    material = GLASS

    def render(self):
        return cube([2, 20, 12], center=True)


class Trim(AssemblyNode):
    surface = PAINT
    panel = TrimPanel()
    glass = TrimGlass()

    def render(self):
        self.glass.translate([0, 0, 18])


class Bare(Solid2Node):
    """Declares nothing, under nothing: colourless."""

    def render(self):
        return cube([10, 10, 6], center=True)


class Legacy(Solid2Node):
    """A colour written as a string, deprecated."""
    color = LEGACY

    def render(self):
        return cube([10, 10, 10], center=True)


class Lens(Solid2Node):
    """Glass, clear when dark and lit when its port is on."""
    material = GLASS
    live = SignalPort()

    @property
    def color(self):
        return when(self.live.value > 0.5, LIT, CLEAR)

    def render(self):
        return cube([20, 20, 4], center=True)


class Lamp(AssemblyNode):
    lens = Lens()


class Cabin(AssemblyNode):
    """The posed cabin, its lamp switched by a driver."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    floor = Floor()
    seat = Seat()
    knob = Knob()
    front = Pane()
    rear = Pane()
    filmed = FilmPane()
    trim = Trim()
    bare = Bare()
    legacy = Legacy()
    lamp = Lamp()

    switch.drives(lamp.lens.live)

    def render(self):
        self.floor.translate([0, 0, -1])
        self.seat.translate([0, 0, 12])
        self.knob.translate([32, -22, 4])
        self.front.translate([0, -50, 25])
        self.rear.translate([0, 50, 25])
        self.filmed.translate([-62, 0, 20])
        self.trim.translate([62, 0, 10])
        self.bare.translate([-30, -30, 3])
        self.legacy.translate([30, 30, 5])
        self.lamp.translate([0, 0, 62])


class PushKnob(AssemblyNode):
    """The chromed knob on a push rod, so that a press has a joint to
    reach: a control's part rides a coordinate the run owns."""
    push = Prismatic(axis=(0, 1, 0))
    cap = Knob()


class RunningCabin(Cabin):
    """The same cabin, running, its knob a press that switches the
    lamp on."""
    time = Time.running()
    knob = PushKnob()
    Cabin.switch.drives(knob.push, ratio=2.0)

    instructions = {
        'Switch on': Instruction({'switch': 1.0}, duration=0.5),
    }
    controls = {
        'press knob': Button(knob.cap, 'Switch on'),
    }


class ClockedCabin(Cabin):
    """The same cabin, clocked: each switching on is counted."""
    count = State(default=0, dtype=int)
    (Cabin.switch & count).commits(
        count,
        at=lambda sources, targets: lambda switch, count: switch > .5,
        law=lambda sources, targets: lambda switch, count: count + 1)
