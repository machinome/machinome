import math

from build123d import Align, Box, Cylinder, FilletPolyline, Pos, Rot

from machinome.node.build123d import Build123dBentTubeNode, RoundTube

#: The tube stock, in millimetres.
OUTSIDE_DIAMETER = 28
WALL = 2

#: The hoop: two straight legs, each this many degrees from vertical,
#: joined by one bend whose centre is at this height.
LEG_ANGLE = 22.5
BEND_RADIUS = 80
BEND_CENTRE_HEIGHT = 1020

#: The feet stand on this plane, cut horizontal.
FOOT_HEIGHT = 10

#: A cross bore through each leg, parallel to X, at this height.
BORE_DIAMETER = 10
BORE_HEIGHT = 60

#: Where the two leg lines meet, above the bend's centre.
APEX_HEIGHT = BEND_CENTRE_HEIGHT + BEND_RADIUS / math.sin(
    math.radians(LEG_ANGLE))

#: The centreline runs past the feet so the saw has stock to cut: the
#: tube's end lies wholly below the foot plane.
OVERCUT = OUTSIDE_DIAMETER / 2 * math.tan(math.radians(LEG_ANGLE))
END_HEIGHT = FOOT_HEIGHT - OVERCUT * math.cos(math.radians(LEG_ANGLE))
END_Y = (APEX_HEIGHT - END_HEIGHT) * math.tan(math.radians(LEG_ANGLE))
BORE_Y = (APEX_HEIGHT - BORE_HEIGHT) * math.tan(math.radians(LEG_ANGLE))

#: The waste below the feet, and the length of each bore, both larger
#: than what they cut.
WASTE_SIZE = 2000
BORE_LENGTH = 2 * OUTSIDE_DIAMETER


class Hoop(Build123dBentTubeNode):
    """A stand hoop: one tube bent once, its feet cut horizontal and each
    leg bored across."""

    def render(self):
        centreline = FilletPolyline((0, -END_Y, END_HEIGHT),
                                    (0, 0, APEX_HEIGHT),
                                    (0, END_Y, END_HEIGHT),
                                    radius=BEND_RADIUS)
        return RoundTube(centreline, outside_diameter=OUTSIDE_DIAMETER,
                         wall=WALL)

    def adjust(self, tube):
        waste = Pos(0, 0, FOOT_HEIGHT) * Box(
            WASTE_SIZE, WASTE_SIZE, WASTE_SIZE,
            align=(Align.CENTER, Align.CENTER, Align.MAX))
        tube = tube - waste
        for y in (-BORE_Y, BORE_Y):
            tube = tube - Pos(0, y, BORE_HEIGHT) * Rot(0, 90, 0) * Cylinder(
                BORE_DIAMETER / 2, BORE_LENGTH)
        return tube
