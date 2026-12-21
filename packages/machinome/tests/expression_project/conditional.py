# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A synthetic corpus tree that chooses with `machinome.math.when`.

Beside `vocabulary.py` and `sharing.py`, and keyed apart from them, so a
regeneration of the parity fixture leaves every case they pin untouched.
Each marker carries one shape of the conditional the language publishes
as `(C ? A : B)`:

- a choice over the declared driver `phase` alone, and one over the
  driver `lever` alone;
- a condition that is not a comparison, published as `(c != 0)`, over
  each of the two drivers;
- a conditional nested in a side, and one nested in a condition;
- a subexpression used in both sides, so the document publishes it once in
  `bindings` and the conditional reads it from there.

Every side is computable at every snapshot the fixture takes: the expected
values are the producer's own, computed with plain numbers, and Python
computes both arguments of a call before the call. A side not chosen that
cannot be computed is pinned on the published text instead, by
`tests/test_when.py` and the viewer's own tests.
"""

from solid2 import cube

import machinome.math as m
from machinome.math import when
from machinome.node.assembly import AssemblyNode
from machinome.node.solid2 import Solid2Node
from machinome.simulation import Driver
from machinome.units.label import Label


class Marker(Solid2Node):
    """A cube. The geometry is not the point."""

    def __init__(self, label, **kwargs):
        super().__init__(label, **kwargs)
        self.label = label

    def render(self):
        return cube(2, center=True)


class ConditionalTree(AssemblyNode):
    """Two drivers, eight markers, each placed by a conditional."""

    lever = Driver(default=0, range=(-40, 40), unit=Label('step'), dtype=int)
    phase = Driver(default=0.0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.over_time = Marker('over_time')
        self.over_driver = Marker('over_driver')
        self.bare_driver = Marker('bare_driver')
        self.bare_time = Marker('bare_time')
        self.nested_side = Marker('nested_side')
        self.nested_time = Marker('nested_time')
        self.nested_condition = Marker('nested_condition')
        self.shared_side = Marker('shared_side')

    def render(self):
        return [self.over_time, self.over_driver, self.bare_driver,
                self.bare_time, self.nested_side, self.nested_time,
                self.nested_condition, self.shared_side]

    def simulate(self):
        t = self.phase
        lever = self.lever

        # Over the phase alone, and over the lever alone.
        self.over_time.rotate(when(t < 0.5, 90.0 * t, 45.0), [0, 0, 1])
        self.over_driver.translate([when(lever > 10, lever * 0.75, -7.5),
                                    0, 0])

        # A condition that is not a comparison: true where it is not zero.
        self.bare_driver.translate([0, when(lever, 12.0, 4.0), 0])
        self.bare_time.translate([0, 0, when(4.0 * t - 2.0, 7.0, 8.0)])

        # Nested in a side: over both inputs, and over the phase alone.
        self.nested_side.rotate(
            when(t >= 0.25, when(lever < 0, -lever * 1.5, lever + 0.5), 2.5),
            [1, 0, 0])
        self.nested_time.rotate(
            when(t >= 0.75, 5.0, when(t > 0.2, 3.0 * t, -1.0)), [0, 1, 0])

        # Nested in a condition.
        self.nested_condition.translate(
            [0, 0, when(when(lever > 0, t, 1.0 - t) > 0.4, 33.0, 11.0)])

        # One subexpression in both sides, published once in `bindings`.
        shared = m.sin(720.0 * t) * 5.0
        self.shared_side.rotate(when(lever >= 20, shared + 1.0, shared - 1.0),
                                [0, 1, 0])
