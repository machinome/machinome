# A motor whose wheel is in neutral

A shaft a motor turns from the moment the machine is loaded, a wheel that
follows the shaft times a factor an input sets, and a frame nothing moves.
The factor starts at 0: the wheel reads the shaft in every frame and stands
where it is. `src/draw-on-change.test.ts` (N4 to N7) and
`test_draw_on_change.py` (B5) count what is drawn of it.

Written by `machinome export --no-widget` (document version 18) from:

```python
class Dial(Solid2Node):
    turn = Revolute(axis=(0, 0, 1))

    def render(self):
        return cylinder(r=10, h=3)


def geared(sources, target):
    return lambda angle, gear: angle * gear


class Neutral(AssemblyNode):
    engine = Driver(default=1.0, range=(0, 1))
    gear = Driver(default=0.0, range=(-1, 1))

    shaft = Dial()
    wheel = Dial()
    frame = Dial()

    engine.drives(shaft.turn, rate=77.7)
    (shaft.turn & gear).drives(wheel.turn, law=geared)
```
