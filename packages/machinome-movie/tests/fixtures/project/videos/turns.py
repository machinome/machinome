"""The counter before the camera: its take, the steps it is asked to make
and the marks its shots cut on, its camera and its source excerpt. Declared
once, used by the fixture movie `count`."""

from machinome.movie import Camera, Mark, Move, Source, Take, Trigger

from models.counter import Counter


class Turns(Take):
    model = Counter
    export = "../export/counter"
    readiness = "Exported by machinome export; the drums count the crank's turns and carry."
    steps = [Trigger("Turn once"), Mark("one"),
             Move(Counter.crank, to=3240, over=4), Mark("nine"),
             Trigger("Turn once"), Mark("ten")]
    front = Camera(position=(160, -260, 140), target=(0, 0, 20), fov=37)
    relations = Source("../models/counter.py", lines=(150, 153))
