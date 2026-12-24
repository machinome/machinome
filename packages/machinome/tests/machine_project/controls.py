# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""CONTROLS on machines with a `State`.

Each machine is the fixture of the same name in
`tests/running_project/machine.py` -- the five `tools/
generate_control_fixtures.py` exports, and `Unreached` -- to the last
declaration, with a `State` counting the presses of one input put in.
The controls table each publishes is held to its twin's, entry for
entry.
"""

from machinome.math import floor, sin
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


#: Where the rod's lever stands at rest, and how far it swings.
LEVER_AT_REST, LEVER_SWING = 30.0, 20.0


def by_the_rod(source, target):
    """A lever worked through a rod: it stands away from zero at rest and
    turns less and less as the handle goes on."""
    return lambda handle: LEVER_AT_REST + LEVER_SWING * sin(60.0 * handle)


def fine_and_coarse(sources, target):
    return lambda coarse, fine: 5.0 + 2.0 * coarse + 0.1 * fine


def shown(source, target):
    return lambda shut: 4.0 * shut


def turning(source, target):
    return lambda shut: 90.0 * shut


class Linkage(AssemblyNode):
    """`Linkage`: controls whose parts are posed by more than a multiple of
    one input. The lever follows a curved law, and stands turned at rest;
    the table is moved by two inputs, the one with a control counted in
    whole steps of a quarter millimetre; of the buttons' parts, the latch
    is moved by a state alone and the wheel is turned by a motor."""

    handle = Driver(default=0.0, unit=Label('turn'), range=(-1, 1))
    coarse = Driver(default=0, unit=Label('mm'), dtype=int, scale=0.25)
    fine = Driver(default=0.0, unit=Label('div'))
    shut = State(default=1.0)

    lever = CrankBody()
    table = CarriageBody()
    latch = SlideKnob()
    wheel = CrankBody()

    handle.drives(lever.turn, law=by_the_rod)
    (coarse & fine).drives(table.travel, law=fine_and_coarse)
    shut.drives(latch.travel, law=shown)
    shut.drives(wheel.turn, rate=turning)
    (handle & shut).commits(shut, at=lambda sources, targets: (
        lambda handle, shut: handle > 0.5),
        law=lambda sources, targets: lambda handle, shut: 1 - shut)

    instructions = {
        'Latch': Instruction(by={'handle': 1.0}, duration=1.0),
    }
    controls = {
        'move table': Slide(table.marker.knob, coarse,
                            coordinate=table.travel),
        'press latch': Button(latch.knob, 'Latch'),
        'press wheel': Button(wheel.handle, 'Latch', coordinate=wheel.turn),
        'turn lever': Turn(lever.handle, handle, coordinate=lever.turn),
    }

    def render(self):
        self.table.translate([0.0, 60.0, 0.0])
        self.latch.translate([60.0, 0.0, 0.0])
        self.wheel.translate([-60.0, 0.0, 0.0])
