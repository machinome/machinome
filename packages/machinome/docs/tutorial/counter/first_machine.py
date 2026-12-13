"""Your first machine: one part, one input, one slider."""
import cadquery as cq

from machinome import units
from machinome.node.assembly import AssemblyNode
from machinome.node.cadquery import CadQueryNode
from machinome.simulation import Driver


class Block(CadQueryNode):

    def render(self):
        return (cq.Workplane('XY')
                .box(50, 50, 50, centered=(True, True, False))
                .faces('>Z').workplane().hole(20))


class Lifter(AssemblyNode):

    lift = Driver(default=0.0, range=(0.0, 80.0), unit=units.label.Label('mm'))

    block = Block()

    def simulate(self):
        self.block.translate([0, 0, self.lift])
