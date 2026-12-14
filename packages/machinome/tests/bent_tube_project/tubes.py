# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The bent tube's test-only parts (OpenSpec change `bend-a-tube`).

The stand hoop and the straight spreader of the manual's examples are in
`docs/howto/bent_tube/`; these are the shapes that check what the manual
does not show: the rotation of a bend out of the plane of the one before
it, either way, and in the plane turning back; a bend of 180 degrees; values
finer than the bend file writes; each centreline as build123d gives it (a
`Wire`, a `Curve`, the `BuildLine` builder); each result the node refuses;
and a fusion with a CadQuery part.
"""

import cadquery as cq
from build123d import (Box, BuildLine, Circle, FilletPolyline, JernArc,
                       Line, Polyline, Pos, Rectangle, Spline,
                       ThreePointArc, Wire, sweep)

from machinome.node.build123d import Build123dBentTubeNode, RoundTube
from machinome.node.cadquery import CadQueryNode
from machinome.node.fusion import FusionNode

#: The stock of every shape but `FineValues`, in millimetres.
OUTSIDE_DIAMETER = 28
WALL = 2

#: The test shapes' runs and bend radius.
SIDE = 100
RADIUS = 20

#: `FineValues`: stock, runs, bend radius and bend angle, none of them
#: what the bend file writes.
FINE_DIAMETER = 21.3
FINE_WALL = 2.6
FINE_FEED = 33.33333
FINE_RADIUS = 12.3456
FINE_ANGLE = 37.123

#: The bend radii a 28 mm tube cannot turn: its outside radius, and less.
AT_OUTSIDE_RADIUS = 14
UNDER_OUTSIDE_RADIUS = 10

#: The slab `AdjustInThree` cuts through both legs of the U.
SLAB_X = 50
SLAB_THICKNESS = 10

#: Where a CadQuery block crosses the first run of `OutOfPlaneUp`.
BLOCK_SIZE = 20
BLOCK_CENTRE = (40, 0, 0)


def tube(centreline, outside_diameter=OUTSIDE_DIAMETER, wall=WALL):
    return RoundTube(centreline, outside_diameter=outside_diameter,
                     wall=wall)


def u_turn_then_up():
    """A run along +X, a bend of 180 degrees back along -X, a run, and a
    bend of 90 degrees up, out of the U's plane."""
    first = Line((0, 0, 0), (SIDE, 0, 0))
    turn = JernArc(start=(SIDE, 0, 0), tangent=(1, 0, 0), radius=RADIUS,
                   arc_size=180)
    back = Line((SIDE, 2 * RADIUS, 0), (SIDE / 2, 2 * RADIUS, 0))
    corner = 0.5 ** 0.5
    up = ThreePointArc((SIDE / 2, 2 * RADIUS, 0),
                       (SIDE / 2 - RADIUS * corner, 2 * RADIUS,
                        RADIUS - RADIUS * corner),
                       (SIDE / 2 - RADIUS, 2 * RADIUS, RADIUS))
    last = Line((SIDE / 2 - RADIUS, 2 * RADIUS, RADIUS),
                (SIDE / 2 - RADIUS, 2 * RADIUS, RADIUS + SIDE / 2))
    return Wire([first, turn, back, up, last])


def u_turn():
    """A run along +X, a bend of 180 degrees, and a run back."""
    first = Line((0, 0, 0), (SIDE, 0, 0))
    turn = JernArc(start=(SIDE, 0, 0), tangent=(1, 0, 0), radius=RADIUS,
                   arc_size=180)
    back = Line((SIDE, 2 * RADIUS, 0), (0, 2 * RADIUS, 0))
    return Wire([first, turn, back])


##############################################
# The rotation, and the centreline as build123d gives it

class OutOfPlaneUp(Build123dBentTubeNode):
    """+X, a bend to +Y, a bend to +Z: a `Wire`."""

    def render(self):
        return tube(FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                                   (SIDE, SIDE, SIDE), radius=RADIUS))


class OutOfPlaneDown(Build123dBentTubeNode):
    """+X, a bend to +Y, a bend to -Z: the `Curve` of a `BuildLine`."""

    def render(self):
        with BuildLine() as centreline:
            FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                           (SIDE, SIDE, -SIDE), radius=RADIUS)
        return tube(centreline.line)


class PlanarS(Build123dBentTubeNode):
    """+X, a bend to +Y, a bend back to +X, in one plane: the `BuildLine`
    builder itself."""

    def render(self):
        with BuildLine() as centreline:
            FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                           (2 * SIDE, SIDE, 0), radius=RADIUS)
        return tube(centreline)


class UTurnThenUp(Build123dBentTubeNode):
    """A bend of 180 degrees, then one out of its plane."""

    def render(self):
        return tube(u_turn_then_up())


class FineValues(Build123dBentTubeNode):
    """One bend, every value finer than the bend file writes."""

    def render(self):
        first = Line((0, 0, 0), (FINE_FEED, 0, 0))
        bend = JernArc(start=(FINE_FEED, 0, 0), tangent=(1, 0, 0),
                       radius=FINE_RADIUS, arc_size=FINE_ANGLE)
        last = Line(bend @ 1, bend @ 1 + (bend % 1) * FINE_FEED)
        return tube(Wire([first, bend, last]), FINE_DIAMETER, FINE_WALL)


##############################################
# Refused results

class ReturnsPart(Build123dBentTubeNode):
    """The swept solid, returned instead of the tube."""

    def render(self):
        path = Wire([Line((0, 0, 0), (SIDE, 0, 0))])
        section = (path ^ 0) * (Circle(OUTSIDE_DIAMETER / 2)
                                - Circle(OUTSIDE_DIAMETER / 2 - WALL))
        return sweep(section, path)


class ReturnsNone(Build123dBentTubeNode):

    def render(self):
        return None


class ZeroDiameter(Build123dBentTubeNode):

    def render(self):
        return tube(Line((0, 0, 0), (SIDE, 0, 0)), outside_diameter=0)


class WallAsThickAsTheRadius(Build123dBentTubeNode):

    def render(self):
        return tube(Line((0, 0, 0), (SIDE, 0, 0)),
                    wall=OUTSIDE_DIAMETER / 2)


class NotACurve(Build123dBentTubeNode):

    def render(self):
        return tube(Rectangle(SIDE, SIDE))


class TwoPaths(Build123dBentTubeNode):

    def render(self):
        with BuildLine() as centreline:
            Line((0, 0, 0), (SIDE, 0, 0))
            Line((0, SIDE, 0), (SIDE, SIDE, 0))
        return tube(centreline)


class ClosedPath(Build123dBentTubeNode):

    def render(self):
        return tube(FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                                   radius=RADIUS, close=True))


class SplinePath(Build123dBentTubeNode):

    def render(self):
        return tube(Spline((0, 0, 0), (SIDE / 2, SIDE / 4, 0),
                           (SIDE, 0, 0)))


class Kinked(Build123dBentTubeNode):
    """Two runs meeting at a corner with no arc."""

    def render(self):
        return tube(Polyline((0, 0, 0), (SIDE, 0, 0),
                             (1.5 * SIDE, 0.8 * SIDE, 0)))


class AtOutsideRadius(Build123dBentTubeNode):

    def render(self):
        return tube(FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                                   radius=AT_OUTSIDE_RADIUS))


class UnderOutsideRadius(Build123dBentTubeNode):

    def render(self):
        return tube(FilletPolyline((0, 0, 0), (SIDE, 0, 0), (SIDE, SIDE, 0),
                                   radius=UNDER_OUTSIDE_RADIUS))


class AdjustInThree(Build123dBentTubeNode):
    """A slab cut through both legs of a U: three pieces."""

    def render(self):
        return tube(u_turn())

    def adjust(self, stock):
        return stock - Pos(SLAB_X, RADIUS, 0) * Box(SLAB_THICKNESS,
                                                    4 * SIDE, 4 * SIDE)


class AdjustToCurve(Build123dBentTubeNode):

    def render(self):
        return tube(u_turn())

    def adjust(self, stock):
        return Line((0, 0, 0), (SIDE, 0, 0))


class AdjustToNone(Build123dBentTubeNode):

    def render(self):
        return tube(u_turn())

    def adjust(self, stock):
        return None


##############################################
# A fusion

class TubeBlock(CadQueryNode):

    def render(self):
        return cq.Workplane('XY').box(BLOCK_SIZE, BLOCK_SIZE,
                                      BLOCK_SIZE).translate(BLOCK_CENTRE)


class TubeAndBlock(FusionNode):

    def __init__(self):
        self.tube = OutOfPlaneUp()
        self.block = TubeBlock()
        super().__init__()

    def render(self):
        return [self.tube, self.block]
