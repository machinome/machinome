"""The counter with a second crank, wound by the instruction `Turn both`
together with the first: the fixture machine of a take that triggers an
instruction moving two inputs, which a step of a take cannot record."""
from machinome.simulation import Driver, Instruction
from machinome.units.label import Label

from models.counter import Counter, PlainCrank


class TwoCranks(Counter):

    winder = Driver(default=0.0, range=(0.0, 360.0), unit=Label('deg'))

    spare = PlainCrank()

    winder.drives(spare.turn)

    instructions = {
        'Turn once': Instruction(by={'crank': 360.0}, duration=2.0),
        'Turn both': Instruction(by={'crank': 360.0, 'winder': 90.0}, duration=2.0),
    }
