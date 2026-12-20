========================
Give a part its material
========================

.. needs:: solid2

A part can say what it is made of and what covers it: a pane of glass the
inside of a machine is seen through, a knob of chromed steel, a panel of
painted steel, a window under a tinted film. Its **material** is its mass,
and its **surface** is a coating on it, a different kind; both come from
``machinome.material``, and both are described by the four look parameters
of Blender's Principled BSDF. This page makes them, declares them on parts,
chooses a look by state, and says what the browser viewer and OpenSCAD draw.

Make the materials
==================

Define each material once, in a module of your own, and import it wherever
a part is made of it:

.. code-block:: python

   # materials.py
   from machinome.material import Color, Material, SurfaceMaterial

   STEEL = Material('steel', density_kg_m3=7850, base_color='#8a8d8f',
                    metallic=1, roughness=0.4)
   GLASS = Material('glass', base_color='#eef3f2', transmission_weight=1)
   PAINT = SurfaceMaterial('body paint', base_color='#5288a4', roughness=0.3)
   CHROME = SurfaceMaterial('chrome', base_color='#e1e5de', metallic=1,
                            roughness=0.05)
   FILM = SurfaceMaterial('window film', base_color='#20242a',
                          transmission_weight=0.3)
   RUST = Color('#8b3a1a')

A ``Material`` has a name, an optional density in kilograms per cubic metre
and four look parameters; a ``SurfaceMaterial`` has a name and the same four,
and no density. The look parameters take the names, meanings, ranges and
defaults of Blender's Principled BSDF:

.. list-table::
   :header-rows: 1
   :widths: 22 58 20

   * - Parameter
     - Meaning
     - Default
   * - ``base_color``
     - The colour, ``'#rrggbb'`` in sRGB, as Blender writes a colour in hex.
       Where light passes through, it is the tint of that light, so clear
       glass is near white.
     - ``'#e7e7e7'``
   * - ``metallic``
     - From 0, a dielectric such as paint or plastic, to 1, a metal.
     - 0
   * - ``roughness``
     - From 0, a mirror, to 1, fully diffuse.
     - 0.5
   * - ``transmission_weight``
     - From 0, opaque, to 1, letting all light through.
     - 0

``Color('#8b3a1a')`` is a surface with only a colour, drawn as a colour has
always been drawn, at metallic 0.1 and roughness 0.6, and opaque. Every
parameter is checked where the object is made: a colour that is not six
hexadecimal digits after ``#``, a number outside 0 to 1, a ``bool``, an empty
name or a density that is not finite and positive is refused with
``ValueError``, naming the class, the parameter and the value. A colour is
kept in lower case, and two materials are equal when they are of one class
and every parameter is.

Declare them on a part
======================

A part class declares one ``Material`` and one ``SurfaceMaterial`` in its
class body, under names its project chooses. A ``SurfaceMaterial`` written
as ``color`` is the part's surface, so ``color = Color('#5288a4')`` is a
surface too:

.. code-block:: python

   from machinome.node.solid2 import Solid2Node
   from solid2 import cube

   from materials import CHROME, FILM, GLASS, PAINT, STEEL


   class Pane(Solid2Node):
       material = GLASS

       def render(self):
           return cube([90, 2, 50], center=True)


   class Knob(Solid2Node):
       material = STEEL
       color = CHROME

       def render(self):
           return cube([8, 8, 8], center=True)


   class Seat(Solid2Node):
       material = STEEL
       surface = PAINT

       def render(self):
           return cube([50, 30, 24], center=True)


   class FilmedPane(Pane):
       surface = FILM

The framework finds each by its type, in the class's own body, its bases'
and a plain mixin's. ``FilmedPane`` is glass under a film: it takes the
glass from ``Pane`` and adds the film. A subclass replaces an inherited
material by assigning another to the name it is inherited under, and
removes it by assigning ``None``. One material may be declared by any
number of classes.

These are refused with ``TypeError`` when the class is defined, naming
what was found where:

- two ``Material``\ s under two names, or two surfaces, ``color`` included;
- a ``Material`` under ``color``, which names the surface;
- a ``color``, written as a colour or computed by a property, beside a
  surface declared under another name: two surfaces on one part are a
  conflict. Assigning a colour to such a part's ``color`` is refused at the
  assignment.

A material is declared in the class body. One held on an instance, as
``self.material = GLASS`` in an ``__init__``, is refused when the model is
published, naming the attribute: a pane's glass is its class's, so panes of
glass and panels of steel are two classes.

A part's material and surface are no part of its identity: declaring,
changing or removing one rebuilds no geometry and changes no model file.
Production does not read them. A production profile's ``Printed(material)``
and ``Sheet(material, thickness_mm=...)`` take the same ``Material`` class,
and an item whose process names none stays of unknown material whatever
its part declares (:ref:`api-reference`).

What a part shows
=================

A part's look is its surface over its material:

- **A material alone** shows the material's look: glass alone is seen
  through.
- **A surface alone** shows the surface's look.
- **Both**: what passes through is the product of what each lets through,
  the material's colour shows through the surface by what the surface lets
  through and the material itself does not, and the finish is the
  surface's. Paint or a ``Color`` over any material looks exactly like the
  paint, so a ``Color`` on a pane of glass makes it opaque, as paint on
  glass would. ``FilmedPane`` lets through 0.3 and has the film's colour,
  since clear glass has none to show; the same film over steel lets nothing
  through, and its colour is 0.7 of the film's and 0.3 of the steel's,
  mixed in linear light.
- **Neither**: the part shows the look of the nearest assembly above it
  that has one, whole, as a colour has always been inherited, or is drawn
  colourless when none has. A pane with its own glass under a painted
  assembly stays glass.

Choose a look by state
======================

``machinome.math.when`` chooses between two surfaces, a ``Color`` included,
under ``color``. A lamp's glass lens, clear when its switch is off and lit
when it is on:

.. code-block:: python

   from machinome.material import Color, SurfaceMaterial
   from machinome.math import when
   from machinome.motion.ports import SignalPort
   from machinome.node.solid2 import Solid2Node
   from solid2 import cube

   from materials import GLASS

   LIT = Color('#ffe684')
   CLEAR = SurfaceMaterial('clear', base_color='#ffffff',
                           transmission_weight=1)


   class Lens(Solid2Node):
       material = GLASS
       live = SignalPort()

       @property
       def color(self):
           return when(self.live.value > 0.5, LIT, CLEAR)

       def render(self):
           return cube([20, 20, 4], center=True)

The lens is seen through when its port is off and is an opaque yellow when
it is on, on the same body, through reset, restore and replay as any colour
chosen by state. A plain-number condition returns the chosen surface. A
part's ``Material`` does not change with its state: ``when`` over two
``Material``\ s with a symbolic condition is refused with ``TypeError``, and
so is a ``Material`` beside a surface, or a colour string beside a
``Color``, whatever the condition.

What the viewer and OpenSCAD draw
=================================

The browser viewer draws a part in its look's colour, metalness and
roughness, under the one lighting it gives every part. A part that lets
light through is drawn as plain see-through, at an opacity of
``1 − 0.9 × transmission_weight``: clear glass at a tenth of its own colour
and of its reflections, the film above at 0.73. See-through parts are drawn
after the opaque ones, farther first, and do not hide each other: a pane
behind a pane is seen through it. Plain see-through is not real glass:

- nothing seen through glass is tinted by it, and glass neither refracts
  nor reflects the rest of the machine;
- two see-through parts that pass through each other can be drawn in the
  wrong order, since they are ordered part by part;
- a highlighted or hovered pane of clear glass shows its highlight faintly,
  at its own opacity, and a ghosted pane keeps the lesser of its opacity
  and the ghost's;
- a press or a hover on a control seen through a pane lands on the pane,
  as it does on any part in front of a control.

A part whose look is a plain colour is drawn exactly as before. A document
that publishes any other look is format 16, which viewer API
|source_viewer_api| reads (:doc:`/concepts/publishing`).

OpenSCAD draws a look's colour, and an alpha of ``1 − 0.9 ×
transmission_weight`` for what passes through; its preview shows the alpha,
and its full render draws no colour, as before. Metalness and roughness have
no counterpart in OpenSCAD and are not written.
