from build123d import (BendPosition, BuildSheet, BuildSketch, Edge,
                       LengthFrom, Locations, Mode, Rectangle, flange)

from machinome.node.build123d import Build123dBentSheetNode

#: The sheet stock, in millimetres.
STOCK_THICKNESS = 1.0

#: The roof, and the opening cut through it.
ROOF_WIDTH = 251
ROOF_DEPTH = 199
OPENING_WIDTH = 83
OPENING_DEPTH = 76.5
OPENING_CENTRE = (-31, 23)

#: The four skirts folded down from the roof's edges.
SKIRT_LENGTH = 12.5
SKIRT_ANGLE = -90
BEND_RADIUS = 1.0
CORNER_GAP = 2


class Hood(Build123dBentSheetNode):
    """A hood: a roof with an opening and four skirts folded down."""

    def render(self):
        with BuildSheet(thickness=STOCK_THICKNESS) as hood:
            with BuildSketch():
                Rectangle(ROOF_WIDTH, ROOF_DEPTH)
                with Locations(OPENING_CENTRE):
                    Rectangle(OPENING_WIDTH, OPENING_DEPTH,
                              mode=Mode.SUBTRACT)
            outer_edges = hood.rims().sort_by(Edge.length)[-4:]
            flange(outer_edges, length=SKIRT_LENGTH, angle=SKIRT_ANGLE,
                   radius=BEND_RADIUS, gaps=CORNER_GAP,
                   position=BendPosition.MATERIAL_INSIDE,
                   length_from=LengthFrom.OUTER_SHARP)
        return hood
