"""The seesaw before the camera: its take, the steps that rock it and the
marks its shots cut on, its cameras, layers, source excerpt and picture.
Declared once, used by the fixture movies `minimal` and `tour`; the
counter's take is `videos/turns.py`."""

from machinome.movie import Camera, Layer, Mark, Move, Source, Still, Take

from models.seesaw import Seesaw


class Playground(Take):
    model = Seesaw
    export = "../export/seesaw"
    readiness = "Exported by machinome export; the beam tips on its pivot as the seesaw rocks."
    steps = [Move(Seesaw.rock, to=5, over=5), Mark("rise"),
             Move(Seesaw.rock, to=10, over=5), Mark("top"),
             Move(Seesaw.rock, to=15, over=5), Mark("fall"),
             Move(Seesaw.rock, to=20, over=5)]
    far = Camera(position=(400, -600, 300), target=(0, 0, 50), fov=37)
    near = Camera(position=(200, -300, 150), target=(0, 0, 50), fov=37)
    side = Camera(position=(0, -500, 100), target=(0, 0, 50), fov=30)
    rolled = Camera(position=(-150, 250, 120), target=(0, 0, 60), up=(0.15, 0, 1), fov=42)
    ground = Layer(Seesaw.base)
    load = Layer(Seesaw.beam.plank, Seesaw.beam.weight)
    declaration = Source("../models/seesaw.py", lines=(22, 24))
    plate = Still("../media/plate.png", credit="Fixture drawing of a seesaw",
                  rights="Made for the Videomaker test suite", upscale=1.5)

