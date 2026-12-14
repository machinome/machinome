from build123d import Line

from machinome.node.build123d import Build123dBentTubeNode, RoundTube

#: The tube stock, in millimetres.
OUTSIDE_DIAMETER = 28
WALL = 2

#: The spreader's length, cut square.
LENGTH = 1278


class Spreader(Build123dBentTubeNode):
    """A straight spreader: a tube with no bend."""

    def render(self):
        return RoundTube(Line((0, 0, 0), (LENGTH, 0, 0)),
                         outside_diameter=OUTSIDE_DIAMETER, wall=WALL)
