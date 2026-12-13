# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Three roots written twice: once with unit strings, once with labels.

OpenSpec change ``write-a-unit-as-a-label``. `roots(spell)` declares a
POSED root with drivers, ports and joints, a RUNNING root whose bank
holds joint coordinates (a `Revolute`, a `Prismatic`, an `Orbit`, a
`Free` and a mate), and a CLOCKED root with states and a bounded joint,
spelling every unit as `spell(text)`. Called with `str` it is a model as
the catalogue writes it today; called with `Label` it is the same model
written with labels. A unit a joint would only restate as its default is
written anyway, so both spellings reach every declaration kind.

`document(node)` assembles the document a producer publishes for a root,
minus the model paths and the pieces, so the two spellings' documents
can be compared byte for byte.
"""

from solid2 import cube, cylinder

from machinome.math import floor
from machinome.motion.joints import Bound, Free, Orbit, Prismatic, Revolute
from machinome.motion.ports import (RotationalPort, SignalPort, Time,
                                    TranslationalPort)
from machinome.node.assembly import AssemblyNode
from machinome.node.frames import Frame
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Instruction, State


def strokes(sources, targets):
    return lambda crank, count: floor(crank / 360)


def counted(sources, targets):
    return lambda crank, count: count + 1


def roots(spell):
    """`(Posed, Running, Clocked)`, every unit written `spell(text)`."""

    class Arbor(Solid2Node):
        turn = Revolute(axis=(0, 0, 1), unit=spell('deg'))

        def render(self):
            return cylinder(r=10, h=4)

    class Carriage(Solid2Node):
        travel = Prismatic(axis=(1, 0, 0), range=(0, 40), unit=spell('mm'))

        def render(self):
            return cube([20, 6, 6], center=True)

    class Eccentric(Solid2Node):
        swing = Orbit(axis=(0, 0, 1), carries=(5, 0, 0), unit=spell('deg'))

        def render(self):
            return cylinder(r=8, h=2)

    class Floater(Solid2Node):
        pose = Free(at=(0, 0, 0), angle_unit=spell('deg'),
                    length_unit=spell('mm'))

        def render(self):
            return cylinder(r=3, h=6)

    class Gauge(Solid2Node):
        angle = RotationalPort(unit=spell('deg'))
        height = TranslationalPort(unit=spell('mm'))
        level = SignalPort(unit=spell('ratio'))

        def render(self):
            return cube([4, 4, 4], center=True)

    class Pin(Solid2Node):
        hinge = Frame(at=(0, 0, 5), z=(0, 1, 0), x=(1, 0, 0))

        def render(self):
            return cube(2, center=True)

    class Posed(AssemblyNode):
        crank = Driver(default=0.0, range=(0, 360), unit=spell('deg'))
        reach = Driver(default=0.0, range=(0, 40), unit=spell('mm'))
        digit = Driver(default=0, range=(0, 9), dtype=int,
                       unit=spell('digit'))

        arbor = Arbor()
        carriage = Carriage()
        eccentric = Eccentric()
        gauge = Gauge()
        tilted = Arbor(turn=Revolute(axis=(1, 0, 0), range=(-90, 90),
                                     unit=spell('deg')))

        crank.drives(arbor.turn, ratio=2.0)
        crank.drives(eccentric.swing)
        crank.drives(gauge.angle)
        crank.drives(tilted.turn, ratio=0.25)
        reach.drives(carriage.travel)
        reach.drives(gauge.height)
        digit.drives(gauge.level, ratio=0.1)

        def render(self):
            self.carriage.translate([0.0, 30.0, 0.0])
            self.gauge.translate([30.0, 0.0, 0.0])

    class Running(AssemblyNode):
        time = Time.running()

        crank = Driver(default=0.0, unit=spell('deg'))
        lift = Driver(default=0.0, range=(0, 30), unit=spell('mm'))

        arbor = Arbor()
        carriage = Carriage()
        eccentric = Eccentric()
        floater = Floater()
        pin = Pin()
        hinge_pin = Frame(at=(0, 40, 0), z=(0, 0, 1))

        swing = pin.hinge.on(hinge_pin, Revolute(range=(-135, 135),
                                                 unit=spell('deg')))

        crank.drives(arbor.turn, ratio=2.0)
        crank.drives(eccentric.swing, ratio=-1.0)
        crank.drives(swing, ratio=0.5)
        lift.drives(carriage.travel)
        lift.drives(floater.pose.x, ratio=0.5)
        lift.drives(floater.pose.y, ratio=0.25)
        lift.drives(floater.pose.z)
        crank.drives(floater.pose.roll, ratio=2.0)
        crank.drives(floater.pose.pitch, ratio=-1.0)
        crank.drives(floater.pose.yaw, ratio=3.0)

        instructions = {
            'Park': Instruction({'crank': 40.0}, duration=0.5),
        }

        def render(self):
            self.carriage.translate([0.0, 30.0, 0.0])

    class Slide(Solid2Node):
        travel = Prismatic(axis=(1, 0, 0), unit=spell('mm'))

        def render(self):
            return cube([20, 6, 6], center=True)

    class Clocked(AssemblyNode):
        crank = Driver(default=0.0, unit=spell('deg'))
        selector = Driver(default=0.0, range=(0, 9), unit=spell('digit'))
        count = State(default=0, range=(0, 99), dtype=int,
                      unit=spell('cycle'))

        dial = Arbor()
        knob = Slide(travel=Prismatic(
            axis=(0, 1, 0), unit=spell('mm'),
            range=(0, Bound(
                lambda travel, turn: 54.0 * (
                    turn - 360 * floor(turn / 360) < 1),
                reads=(dial.turn,)))))

        (crank & count).commits(count, at=strokes, law=counted)

        crank.drives(dial.turn)
        selector.drives(knob.travel, ratio=6.0)

    return Posed, Running, Clocked


def document(node):
    """The document a producer assembles for `node`, minus the two keys
    a producer owns: the model paths it resolves, and `pieces`. The
    sequence is `export_node`'s, the clocked machine included."""
    from machinome.core.serializer import (
        compiled_clocked, compiled_controls, compiled_program, document_body,
        drivers_table, instructions_table, serialize_node, symbolic_document)
    from machinome.simulation.enumeration import bind_declared_defaults

    bind_declared_defaults(node)
    program, initial = compiled_program(node)
    clocked, bank = compiled_clocked(node)
    with symbolic_document(node) as (declarations, instructions):
        root = serialize_node(node, lambda rigid: rigid.name,
                              graph_values=True)
        drivers = drivers_table(declarations)
        events = instructions_table(
            instructions,
            version_five_or_above=(program is not None
                                   or clocked is not None))
    body = document_body(node, root, drivers, events, program,
                         initial if program is not None else bank,
                         controls=compiled_controls(program, initial),
                         clocked=clocked)
    body['root'] = root
    return body
