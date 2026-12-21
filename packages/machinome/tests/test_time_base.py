# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A model declares no time base and reads no time.

Every machine has one clock, in elapsed seconds from rest, which a test
reads as `sim.time` and nothing in a model reads. `self.time` read
anywhere in a model, under a simulation or in a build, is refused where
it is read, with a `TypeError` saying what to write instead: a part that
moves as time passes is a motor, `on = Driver(default=1)` and
`on.drives(part, rate=...)`. The declarations of a time base are refused
where the class is created (`tests/test_machine_refusals.py`).
"""

import warnings

from solid2 import cube

from machinome.node.assembly import AssemblyNode
from machinome.node.fusion import FusionNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver, Sim, State

from .base import BaseNodeTest
from .machine_project.parts import Dial
from .meta_project.parts import Cube


##############################################
# self.time, refused where it is read

class InRender(AssemblyNode):
    """Turns a part by the time in render()."""

    def __init__(self):
        self.cube = Cube()
        super().__init__()

    def render(self):
        self.cube.rotate(360 * self.time, [0, 0, 1])
        return [self.cube]


class InSimulate(AssemblyNode):
    """Turns a part by the time in simulate(), beside a driver."""

    crank = Driver(default=0.0)

    def __init__(self):
        self.cube = Cube()
        super().__init__()

    def render(self):
        return [self.cube]

    def simulate(self):
        self.cube.rotate(6 * self.time + self.crank, [0, 0, 1])


class Counting(InSimulate):
    """`InSimulate` with a `State`."""

    turns = State(default=0, dtype=int)


class Fused(FusionNode):
    """A fusion that reads the time."""

    def render(self):
        return [Cube().translate([self.time, 0, 0])]


class Leaf(Solid2Node):
    """A leaf that reads the time."""

    def render(self):
        return cube(1 + self.time)


class SelfTimeRefusedTest(BaseNodeTest):
    """`self.time` raises `TypeError` wherever a model reads it, the
    message naming a signal and a `rate=`."""

    def assertNamesWhatToWrite(self, message, cls):
        self.assertIn(cls.__name__, message)
        self.assertIn('self.time', message)
        self.assertIn('on = Driver(default=1)', message)
        self.assertIn('on.drives(<part>, rate=', message)
        self.assertIn('sim.time', message)

    def test_read_in_render_in_a_build(self):
        node = InRender()
        with warnings.catch_warnings():
            warnings.simplefilter('error', FutureWarning)
            with self.assertRaises(TypeError) as caught:
                node.render()
        # No deprecation stands in for the refusal.
        self.assertNamesWhatToWrite(str(caught.exception), InRender)

    def test_read_in_simulate_at_a_keyframe(self):
        node = InSimulate()
        with self.assertRaises(TypeError) as caught:
            node.set_state(crank=10.0)
        self.assertNamesWhatToWrite(str(caught.exception), InSimulate)

    def test_read_in_simulate_under_a_simulation(self):
        for cls in (InSimulate, Counting):
            with self.subTest(model=cls.__name__):
                with self.assertRaises(TypeError) as caught:
                    Sim(cls())
                self.assertNamesWhatToWrite(str(caught.exception), cls)

    def test_read_on_a_fusion(self):
        with self.assertRaises(TypeError) as caught:
            Fused().render()
        self.assertNamesWhatToWrite(str(caught.exception), Fused)

    def test_read_on_a_leaf(self):
        with self.assertRaises(TypeError) as caught:
            Leaf().time
        self.assertNamesWhatToWrite(str(caught.exception), Leaf)


##############################################
# What to write instead

class Hand(AssemblyNode):
    """The hand of a clock: one turn a minute, moved by a motor on a
    driver that is on from the moment the machine is built."""

    on = Driver(default=1.0, range=(0, 1))

    hand = Dial()

    on.drives(hand.turn, rate=6)


class WhatToWriteTest(BaseNodeTest):
    """The motor the refusals name moves the part as time passes."""

    def test_a_default_on_motor_moves_the_hand(self):
        sim = Sim(Hand())
        sim.run(2.5)
        self.assertEqual(sim.node.hand.turn.value, 15.0)
        self.assertEqual(sim.time, 2.5)
