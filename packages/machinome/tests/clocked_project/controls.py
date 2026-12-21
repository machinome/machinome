# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""CONTROLS on machines with a `State` and no time base.

Each machine is the running fixture of the same name in
`tests/running_project/machine.py` -- the five `tools/
generate_control_fixtures.py` exports, and `Unreached` -- to the last
declaration, with `time = Time.running()` taken out and a `State`
counting the presses of one input put in. The controls table each
publishes is held to the running one, entry for entry.
"""

from machinome.math import floor
from machinome.node.assembly import AssemblyNode
from machinome.simulation import (Button, Driver, Instruction, Slide, State,
                                  Turn)
from machinome.units.label import Label

from ..running_project.machine import (CarriageBody, CrankBody, DialArbor,
                                       SlideKnob, TiltedBody, carried_column)
from ..running_project.parts import Block


def whole(sources, targets):
    """A count of the whole units an input has passed."""
    return lambda value, count: floor(value)


def counted(sources, targets):
    return lambda value, count: count + 1


class Columns(AssemblyNode):
    """`Columns`: a `Button` and a `Turn` on each of two dials."""

    units_entry = Driver(default=0.0, unit=Label('digit'))
    tens_entry = Driver(default=0.0, unit=Label('digit'))
    added = State(default=0, dtype=int)

    units = DialArbor()
    tens = DialArbor()
    frame = Block()

    units_entry.drives(units.turn, ratio=-36.0)
    (tens_entry & units.turn).drives(tens.turn, law=carried_column)
    (units_entry & added).commits(added, at=whole, law=counted)

    instructions = {
        'Add one': Instruction(by={'units_entry': 1.0}, duration=1.0),
        'Add ten': Instruction(by={'tens_entry': 1.0}, duration=1.0),
    }
    controls = {
        'units dial': Button(units.dial, 'Add one'),
        'tens dial': Button(tens.dial, 'Add ten'),
        'turn units': Turn(units.dial, units_entry),
        'turn tens': Turn(tens.dial, tens_entry),
    }

    def render(self):
        self.tens.translate([60.0, 0.0, 0.0])
        self.frame.translate([0.0, -60.0, 0.0])


class Selector(AssemblyNode):
    """`Selector`: a `Slide` and a `Button` on one prismatic part."""

    setting = Driver(default=0.0, unit=Label('step'))
    detents = State(default=0, dtype=int)

    selector = SlideKnob()

    setting.drives(selector.travel, ratio=6.0)
    (setting & detents).commits(detents, at=whole, law=counted)

    instructions = {
        'One detent': Instruction(by={'setting': 1.0}, duration=1.0),
    }
    controls = {
        'press selector': Button(selector.knob, 'One detent'),
        'slide selector': Slide(selector.knob, setting),
    }


class Crank(AssemblyNode):
    """`Crank`: one body, two freedoms, each control selecting one."""

    rotation = Driver(default=0.0, unit=Label('turn'))
    elevation = Driver(default=0.0, unit=Label('mm'))
    turns = State(default=0, dtype=int)

    crank = CrankBody()

    rotation.drives(crank.turn, ratio=360.0)
    elevation.drives(crank.lift, ratio=8.0)
    (rotation & turns).commits(turns, at=whole, law=counted)

    instructions = {
        'One revolution': Instruction(by={'rotation': 1.0}, duration=1.0),
    }
    controls = {
        'lift crank': Slide(crank.handle, elevation, coordinate=crank.lift),
        'rotate crank': Turn(crank.handle, rotation, coordinate=crank.turn),
        'turn crank': Button(crank.handle, 'One revolution',
                             coordinate=crank.turn),
    }

    def render(self):
        self.crank.translate([0.0, 0.0, 30.0])


class Tilted(AssemblyNode):
    """`Tilted`: two non-parallel joints, the slide on a negative
    ratio."""

    angle = Driver(default=0.0, unit=Label('deg'))
    reach = Driver(default=0.0, unit=Label('mm'))
    swings = State(default=0, dtype=int)

    stack = TiltedBody()

    angle.drives(stack.swing, ratio=1.0)
    reach.drives(stack.shift, ratio=-2.5)
    (angle & swings).commits(swings, at=whole, law=counted)

    instructions = {
        'Swing': Instruction(by={'angle': 1.0}, duration=1.0),
    }
    controls = {
        'shift stack': Slide(stack.plate, reach, coordinate=stack.shift),
        'swing stack': Turn(stack.plate, angle, coordinate=stack.swing),
    }

    def render(self):
        self.stack.translate([0.0, 0.0, 15.0])


class Register(AssemblyNode):
    """`Register`: a `Slide` reaching past the knob's nearest joint to
    the carriage it rides on."""

    shift = Driver(default=0.0, unit=Label('mm'))
    spin = Driver(default=0.0, unit=Label('deg'))
    shifts = State(default=0, dtype=int)

    register = CarriageBody()

    shift.drives(register.travel, ratio=1.0)
    spin.drives(register.marker.turn, ratio=1.0)
    (shift & shifts).commits(shifts, at=whole, law=counted)

    instructions = {
        'Shift': Instruction(by={'shift': 1.0}, duration=1.0),
    }
    controls = {
        'shift register': Slide(register.marker.knob, shift,
                                coordinate=register.travel),
        'turn marker': Turn(register.marker.knob, spin,
                            coordinate=register.marker.turn),
    }

    def render(self):
        self.register.translate([0.0, 40.0, 0.0])


class Unreached(AssemblyNode):
    """`Unreached`: the `Turn` names `tens_entry`, which does not reach
    `units.turn` at all."""

    units_entry = Driver(default=0.0, unit=Label('digit'))
    tens_entry = Driver(default=0.0, unit=Label('digit'))
    added = State(default=0, dtype=int)

    units = DialArbor()
    tens = DialArbor()

    units_entry.drives(units.turn, ratio=-36.0)
    (tens_entry & units.turn).drives(tens.turn, law=carried_column)
    (units_entry & added).commits(added, at=whole, law=counted)

    instructions = {
        'Add one': Instruction(by={'units_entry': 1.0}, duration=1.0),
    }
    controls = {
        'turn units': Turn(units.dial, tens_entry),
    }
