# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The bent sheet's test-only parts (OpenSpec change `bend-a-sheet`).

The hood of the manual's examples is in `docs/howto/bent_sheet/`; these
are the shapes that check what the manual does not show: the K-factor in
both modes, folds of two radii in two directions, non-integer notes, a
round hole, the reference surface, a plate with no bend, the parameters
found by type, and each result the node refuses.
"""

import cadquery as cq
from build123d import (Axis, BendPosition, Box, BuildSheet, BuildSketch,
                       Circle, Edge, LengthFrom, Locations, Mode, Plane, Pos,
                       Rectangle, SheetMetalParameters, SheetSurface, Shell,
                       flange, thicken)

from machinome.node.build123d import Build123dBentSheetNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.fusion import FusionNode

#: The hood of the manual's examples, folded here at another K-factor.
HOOD_THICKNESS = 1.0
HOOD_K_FACTOR = 0.3
ROOF_WIDTH = 251
ROOF_DEPTH = 199
OPENING_WIDTH = 83
OPENING_DEPTH = 76.5
OPENING_CENTRE = (-31, 23)
SKIRT_LENGTH = 12.5
SKIRT_ANGLE = -90
HOOD_RADIUS = 1.0
CORNER_GAP = 2

#: A plate folded at both ends.
PLATE_WIDTH = 100
PLATE_DEPTH = 40
FLANGE_LENGTH = 10
PLATE_THICKNESS = 2.0

#: The two folds of `TwoRadii`: one up, one down, of two radii.
UP_ANGLE = 90
UP_RADIUS = 1.0
DOWN_ANGLE = -60
DOWN_RADIUS = 4.0

#: `NonInteger`'s stock and fold, none of them a whole number.
THIN_THICKNESS = 0.8
THIN_K_FACTOR = 0.44
SHALLOW_ANGLE = 22.5
WIDE_RADIUS = 12.5

#: `RoundHole`'s hole.
HOLE_RADIUS = 5
HOLE_CENTRE = (-20, 0)

#: Where a CadQuery block crosses the hood's roof, clear of its opening.
BLOCK_SIZE = 20
BLOCK_CENTRE = (60, -50, 0)


def hood_sheet_builder(k_factor):
    with BuildSheet(thickness=HOOD_THICKNESS, k_factor=k_factor) as hood:
        with BuildSketch():
            Rectangle(ROOF_WIDTH, ROOF_DEPTH)
            with Locations(OPENING_CENTRE):
                Rectangle(OPENING_WIDTH, OPENING_DEPTH, mode=Mode.SUBTRACT)
        outer_edges = hood.rims().sort_by(Edge.length)[-4:]
        flange(outer_edges, length=SKIRT_LENGTH, angle=SKIRT_ANGLE,
               radius=HOOD_RADIUS, gaps=CORNER_GAP,
               position=BendPosition.MATERIAL_INSIDE,
               length_from=LengthFrom.OUTER_SHARP)
    return hood


def hood_shell(parameters):
    roof = Rectangle(ROOF_WIDTH, ROOF_DEPTH)
    opening = Pos(*OPENING_CENTRE) * Rectangle(OPENING_WIDTH, OPENING_DEPTH)
    plate = Shell((roof - opening).face())
    outer_edges = plate.rims().sort_by(Edge.length)[-4:]
    return flange(outer_edges, length=SKIRT_LENGTH, angle=SKIRT_ANGLE,
                  radius=HOOD_RADIUS, gaps=CORNER_GAP,
                  position=BendPosition.MATERIAL_INSIDE,
                  length_from=LengthFrom.OUTER_SHARP,
                  sheet_parameters=parameters)


def plate_flanged_at_its_end(parameters, angle=UP_ANGLE, radius=UP_RADIUS):
    plate = Shell(Rectangle(PLATE_WIDTH, PLATE_DEPTH).face())
    end = plate.edges().filter_by(Axis.Y).sort_by(Axis.X)[-1]
    return flange(end, length=FLANGE_LENGTH, angle=angle, radius=radius,
                  sheet_parameters=parameters)


class BuilderHoodSoftK(Build123dBentSheetNode):

    def render(self):
        return hood_sheet_builder(HOOD_K_FACTOR)


class AlgebraHoodSoftK(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=HOOD_THICKNESS,
                                 k_factor=HOOD_K_FACTOR)

    def render(self):
        return hood_shell(self.stock)


class TwoRadii(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        plate = Shell(Rectangle(PLATE_WIDTH, PLATE_DEPTH).face())
        first = plate.edges().filter_by(Axis.Y).sort_by(Axis.X)[0]
        once = flange(first, length=FLANGE_LENGTH, angle=UP_ANGLE,
                      radius=UP_RADIUS, sheet_parameters=self.stock)
        second = once.edges().filter_by(Axis.Y).sort_by(Axis.X)[-1]
        return flange(second, length=FLANGE_LENGTH, angle=DOWN_ANGLE,
                      radius=DOWN_RADIUS, sheet_parameters=self.stock)


class NonInteger(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=THIN_THICKNESS,
                                 k_factor=THIN_K_FACTOR)

    def render(self):
        return plate_flanged_at_its_end(self.stock, SHALLOW_ANGLE,
                                        WIDE_RADIUS)


class RoundHole(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        plate = Rectangle(PLATE_WIDTH, PLATE_DEPTH) - Pos(*HOLE_CENTRE) * \
            Circle(HOLE_RADIUS)
        sheet = Shell(plate.face())
        end = sheet.edges().filter_by(Axis.Y).sort_by(Axis.X)[-1]
        return flange(end, length=FLANGE_LENGTH, angle=UP_ANGLE,
                      radius=UP_RADIUS, sheet_parameters=self.stock)


class InsideShell(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS,
                                 sheet_surface=SheetSurface.INSIDE)

    def render(self):
        return plate_flanged_at_its_end(self.stock)


class OutsideShell(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS,
                                 sheet_surface=SheetSurface.OUTSIDE)

    def render(self):
        return plate_flanged_at_its_end(self.stock)


def plate_builder(surface):
    with BuildSheet(thickness=PLATE_THICKNESS,
                    sheet_surface=surface) as sheet:
        with BuildSketch():
            Rectangle(PLATE_WIDTH, PLATE_DEPTH)
        end = sheet.edges().filter_by(Axis.Y).sort_by(Axis.X)[-1]
        flange(end, length=FLANGE_LENGTH, angle=UP_ANGLE, radius=UP_RADIUS)
    return sheet


class InsideBuilder(Build123dBentSheetNode):

    def render(self):
        return plate_builder(SheetSurface.INSIDE)


class OutsideBuilder(Build123dBentSheetNode):

    def render(self):
        return plate_builder(SheetSurface.OUTSIDE)


class PlainPlate(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        return Shell(Rectangle(PLATE_WIDTH, PLATE_DEPTH).face())


##############################################
# The parameters, found by type

class Material:
    """A plain mixin, not a node, declaring the parameters."""

    gauge = SheetMetalParameters(thickness=PLATE_THICKNESS)


class FromMixin(Material, Build123dBentSheetNode):

    def render(self):
        return plate_flanged_at_its_end(self.gauge)


class Undeclared(InsideShell):
    """Its base's parameters, shadowed by a name bound to None."""

    stock = None

    def render(self):
        return plate_flanged_at_its_end(InsideShell.stock)


##############################################
# Refused results

class BuilderAndDeclared(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        return plate_builder(SheetSurface.INSIDE)


class ShellWithout(Build123dBentSheetNode):

    def render(self):
        return plate_flanged_at_its_end(
            SheetMetalParameters(thickness=PLATE_THICKNESS))


class ReturnsSolid(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        return thicken(plate_flanged_at_its_end(self.stock),
                       sheet_parameters=self.stock)


class EmptyBuilder(Build123dBentSheetNode):

    def render(self):
        with BuildSheet(thickness=PLATE_THICKNESS) as sheet:
            pass
        return sheet


class TwoPlacements(Build123dBentSheetNode):

    def render(self):
        with BuildSheet(Plane.XY, Plane.XY.offset(30),
                        thickness=PLATE_THICKNESS) as sheet:
            with BuildSketch():
                Rectangle(PLATE_WIDTH, PLATE_DEPTH)
        return sheet


class SharpBox(Build123dBentSheetNode):
    stock = SheetMetalParameters(thickness=PLATE_THICKNESS)

    def render(self):
        return Box(10, 10, 10).shells()[0]


##############################################
# A fusion

class HoodBlock(CadQueryNode):

    def render(self):
        return cq.Workplane('XY').box(BLOCK_SIZE, BLOCK_SIZE,
                                      BLOCK_SIZE).translate(BLOCK_CENTRE)


class HoodAndBlock(FusionNode):

    def __init__(self):
        self.hood = AlgebraHoodSoftK()
        self.block = HoodBlock()
        super().__init__()

    def render(self):
        return [self.hood, self.block]
