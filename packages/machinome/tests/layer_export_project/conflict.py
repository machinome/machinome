# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`car.py:Car` whose `glass` declares a second `Layer('trim', ...)`, a
different object of the key `shell` declares: two parts a one-layer export
of `brakes` drops. The export is refused as the whole export of this model
is, though neither part is kept.

A part naming the key `brakes` is on the layer `brakes`, so the conflict
the export must still refuse cannot be on that key."""

from machinome.layers import Layer

from . import car


class DecoratedGlass(car.Glass):
    layers = Layer('trim', label='Decoration')


class Body(car.Body):
    glass = DecoratedGlass()


class Car(car.Car):
    body = Body()
