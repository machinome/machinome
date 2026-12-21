# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A showroom of coated and sheened surfaces: the scratch model of a
surface's coat and sheen.

The originating project is the Pobeda car (`pobeda-car-1955` in the
catalogue's `engines-reconstruction` repository), whose Blender master
lacquers its two paints and its ivory plastic (OpenSpec change
`read-a-blend-parts-surface`, design Decision 8). Every coated or sheened
panel stands beside its twin without the layer, so a picture can measure
the layer alone:

- the car's three coated materials, the Baltic blue lacquer, the enamel
  and the ivory plastic, each beside its uncoated twin;
- the car's woven cloth with a sheen, beside its twin without;
- a surface with both a coat and a sheen, its other layer parameters away
  from their defaults;
- the car's glass under a coat;
- a plain `Color`;
- an assembly lacquered over a part that declares nothing;
- a lamp with one switch and two parts on it: a shade lacquered when the
  switch is on and matt when it is off, and a cushion of velvet when on and
  felt when off, the matt and the felt their twins' colour and finish
  without the layer, so switching changes a coat and a sheen on unmoved
  bodies and nothing else.

`Showroom` is posed; `RunningShowroom` and `ClockedShowroom` are its
running and clocked twins.
"""
from solid2 import scale, sphere

from machinome.material import Color, SurfaceMaterial
from machinome.math import when
from machinome.motion.ports import SignalPort, Time
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Instruction, State

#: The car's Baltic blue, lacquered, and its twin without the coat.
LACQUER = SurfaceMaterial('lacquered paint', base_color='#5288a4',
                          metallic=0.15, roughness=0.27, coat_weight=0.5)
MATT = SurfaceMaterial('matt paint', base_color='#5288a4', metallic=0.15,
                       roughness=0.27)
#: The car's enamel and its twin.
ENAMEL = SurfaceMaterial('enamel', base_color='#be221b', metallic=0.08,
                         roughness=0.25, coat_weight=0.5)
BARE_ENAMEL = SurfaceMaterial('bare enamel', base_color='#be221b',
                              metallic=0.08, roughness=0.25)
#: The car's ivory plastic and its twin.
IVORY = SurfaceMaterial('ivory plastic', base_color='#e9ce92',
                        roughness=0.32, coat_weight=0.18)
BARE_IVORY = SurfaceMaterial('bare ivory', base_color='#e9ce92',
                             roughness=0.32)
#: The car's woven cloth with a sheen, and its twin.
VELVET = SurfaceMaterial('velvet', base_color='#e1caa4', roughness=0.88,
                         sheen_weight=1)
FELT = SurfaceMaterial('felt', base_color='#e1caa4', roughness=0.88)
#: A coat and a sheen together, every layer parameter away from its
#: default.
SATIN = SurfaceMaterial('lacquered satin', base_color='#7c4f35',
                        roughness=0.62, coat_weight=0.3, coat_roughness=0.1,
                        sheen_weight=0.6, sheen_roughness=0.3,
                        sheen_tint='#ffd8b0')
#: The car's glass, coated.
COATED_GLASS = SurfaceMaterial('coated glass', base_color='#a3c4cc',
                               roughness=0.09, transmission_weight=0.91,
                               coat_weight=0.5)
#: A plain colour.
PLAIN = Color('#869093')


class Panel(Solid2Node):
    """A rounded panel, so a coat's highlight shows from any side."""

    def render(self):
        return scale([1.2, 0.5, 1.0])(sphere(r=10, _fn=48))


class Lacquered(Panel):
    color = LACQUER


class Matt(Panel):
    color = MATT


class Enamel(Panel):
    color = ENAMEL


class BareEnamel(Panel):
    color = BARE_ENAMEL


class Ivory(Panel):
    color = IVORY


class BareIvory(Panel):
    color = BARE_IVORY


class Velvet(Panel):
    color = VELVET


class Felt(Panel):
    color = FELT


class Satin(Panel):
    color = SATIN


class CoatedGlass(Panel):
    color = COATED_GLASS


class Plain(Panel):
    color = PLAIN


class Undeclared(Panel):
    """Declares nothing: it shows its assembly's lacquer."""


class Bonnet(AssemblyNode):
    surface = LACQUER
    panel = Undeclared()


class Shade(Panel):
    """Lacquered when its port is on, matt when off."""
    live = SignalPort()

    @property
    def color(self):
        return when(self.live.value > 0.5, LACQUER, MATT)


class Cushion(Panel):
    """Velvet when its port is on, felt when off."""
    live = SignalPort()

    @property
    def color(self):
        return when(self.live.value > 0.5, VELVET, FELT)


class Lamp(AssemblyNode):
    shade = Shade()
    cushion = Cushion()

    def render(self):
        self.shade.translate([-15, 0, 0])
        self.cushion.translate([15, 0, 0])


class Showroom(AssemblyNode):
    """The posed showroom, its lamp switched by a driver."""
    switch = Driver(default=0.0, range=(0.0, 1.0))
    lacquered = Lacquered()
    matt = Matt()
    enamel = Enamel()
    bare_enamel = BareEnamel()
    ivory = Ivory()
    bare_ivory = BareIvory()
    velvet = Velvet()
    felt = Felt()
    satin = Satin()
    glass = CoatedGlass()
    plain = Plain()
    bonnet = Bonnet()
    lamp = Lamp()

    switch.drives(lamp.shade.live)
    switch.drives(lamp.cushion.live)

    def render(self):
        for x, part in ((-75, self.lacquered), (-45, self.matt),
                        (-15, self.enamel), (15, self.bare_enamel),
                        (45, self.ivory), (75, self.bare_ivory)):
            part.translate([x, 0, 0])
        for x, part in ((-75, self.velvet), (-45, self.felt),
                        (-15, self.satin), (15, self.glass),
                        (45, self.plain), (75, self.bonnet)):
            part.translate([x, 30, 0])
        self.lamp.translate([0, 60, 0])


class RunningShowroom(Showroom):
    """The same showroom, running: an instruction switches the lamp on."""
    time = Time.running()

    instructions = {
        'Switch on': Instruction({'switch': 1.0}, duration=0.5),
    }


class ClockedShowroom(Showroom):
    """The same showroom, clocked: each switching on is counted."""
    count = State(default=0, dtype=int)
    (Showroom.switch & count).commits(
        count,
        at=lambda sources, targets: lambda switch, count: switch > .5,
        law=lambda sources, targets: lambda switch, count: count + 1)
