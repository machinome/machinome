========================
Give a part its material
========================

.. needs:: solid2

A part can say what it is made of and what covers it: a pane of glass the
inside of a machine is seen through, a knob of chromed steel, a panel of
painted steel, a window under a tinted film. Its **material** is its mass,
and its **surface** is a coating on it, a different kind; both come from
``machinome.material``, and both are described by the four look parameters
of Blender's Principled BSDF, to which a surface adds a clear coat and a
sheen. This page makes them, declares them on parts, chooses a look by
state, says what the browser viewer and OpenSCAD draw, and what a part read
from a Blender file shows.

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

A ``SurfaceMaterial`` takes five more, by the names, ranges and defaults of
the Principled BSDF's coat and sheen in Blender 4.0, and a ``Material``
takes none of them. A **coat** is a clear glossy layer over the surface, the
lacquer over a car's paint; a **sheen** is a soft rim of light at grazing
angles, as on velvet or woven cloth:

.. code-block:: python

   LACQUERED = SurfaceMaterial('lacquered paint', base_color='#5288a4',
                               metallic=0.15, roughness=0.27, coat_weight=0.5)
   VELVET = SurfaceMaterial('velvet', base_color='#e1caa4', roughness=0.88,
                            sheen_weight=1)

.. list-table::
   :header-rows: 1
   :widths: 22 58 20

   * - Parameter
     - Meaning
     - Default
   * - ``coat_weight``
     - How much clear coat lies over the surface, from 0, none, to 1.
     - 0
   * - ``coat_roughness``
     - The coat's own roughness, from 0, a mirror, to 1.
     - 0.03
   * - ``sheen_weight``
     - How much sheen, from 0, none, to 1.
     - 0
   * - ``sheen_roughness``
     - The sheen's roughness, from 0 to 1.
     - 0.5
   * - ``sheen_tint``
     - The sheen's colour, ``'#rrggbb'`` in sRGB.
     - ``'#ffffff'``

A coat's roughness, or a sheen's roughness and tint, matters only where its
weight is above 0. ``Color('#8b3a1a')`` is a surface with only a colour,
drawn as a colour has always been drawn, at metallic 0.1 and roughness 0.6,
opaque, with no coat and no sheen. Every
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
- **A surface alone** shows the surface's look, its coat and sheen
  included.
- **Both**: what passes through is the product of what each lets through,
  the material's colour shows through the surface by what the surface lets
  through and the material itself does not, and the finish is the
  surface's, its coat and sheen included. Paint or a ``Color`` over any
  material looks exactly like the paint, so a ``Color`` on a pane of glass
  makes it opaque, as paint on glass would. ``FilmedPane`` lets through 0.3
  and has the film's colour, since clear glass has none to show; the same
  film over steel lets nothing through, and its colour is 0.7 of the film's
  and 0.3 of the steel's, mixed in linear light. A material alone has no
  coat and no sheen.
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

A part with a coat or a sheen is drawn with three.js's own clear coat and
sheen over the same colour, metalness, roughness and transmission. The
sheen is plain to see: velvet at a sheen weight of 1 is paler, with a light
rim where it turns from the eye. The coat adds a crisper highlight, and is
faint under the viewer's plain surroundings: a lacquered paint and the same
paint without its coat look nearly alike from most views. Hovering,
highlighting, dimming and ghosting act on such a part as on any other, and
leave its coat and sheen as they are, so a dimmed lacquered part keeps its
gloss.

A part whose look is a plain colour is drawn exactly as before. A document
that publishes any other look requires format 16, and one that publishes a
coat or a sheen format 17; the current source publishes format 18, which
viewer API |source_viewer_api| reads (:doc:`/concepts/publishing`). A document without a coat or a sheen is
published exactly as it was before coats and sheens existed.

OpenSCAD draws a look's colour, and an alpha of ``1 − 0.9 ×
transmission_weight`` for what passes through; its preview shows the alpha,
and its full render draws no colour, as before. Metalness, roughness, a
coat and a sheen have no counterpart in OpenSCAD and are not written: a
lacquered part's SCAD is the SCAD of the same part without its lacquer.

.. _blend-surface:

A Blender part's surface
========================

A part read from a Blender file (:ref:`blend-import`) shows the material
its object has in the file, with nothing written in Python: the colour,
metal, roughness, glass, coat and sheen its author gave it there, as a
``SurfaceMaterial`` named as the material is in Blender. The same run of
Blender that reads the mesh reads the material, and the build keeps it
beside the mesh, so a build that runs no Blender still shows it. A part
never built shows nothing from its file.

What is read
------------

The object's material is the one its material slots hold as Blender
evaluates the object, with its modifiers applied; a slot linked to the
object gives the object's material. It is read when it is:

- a material using nodes whose Surface, on the output Blender's real-time
  renderer draws, is fed by a Principled BSDF, through reroutes if any. Its
  Base Color, Metallic, Roughness, Transmission Weight, Coat Weight, Coat
  Roughness, Sheen Weight, Sheen Roughness and Sheen Tint become the
  surface's nine parameters, each a plain value typed in Blender. A colour
  is converted from Blender's linear values to ``'#rrggbb'`` by the sRGB
  curve the rest of machinome uses, and a number is rounded to six
  significant digits, so Blender's 0.27000001 is 0.27;
- or a material without nodes, whose display colour, metallic and
  roughness become the surface's, the rest at their defaults.

An object with no material, or only empty slots, shows nothing from its
file, and nothing is said.

What is not read, and is said
-----------------------------

Whatever else a file holds, the part is built. Where the file holds what a
surface cannot carry, the build says so as a warning on the logger
``node.blender``, naming the part, the object and the file:

- **Another input of the Principled BSDF**, set away from Blender's default
  or fed by a node, an emission, an IOR, a bump on the Normal: the nine are
  read, the part shows the material without that input, and the build
  names it, with the node feeding it.
- **A texture or a node on one of the nine**, a Base Color fed by an image
  or a noise: there is no plain value to read, so the part shows nothing
  from its file, and the build names the input and the node.
- **Another shader** on the Surface, a Mix Shader or an Emission, or
  nothing there, a muted link, a muted Principled BSDF, or no output for
  the real-time renderer: nothing is read, and the build says which.
- **Several materials in the slots**, a material beside an empty slot
  included: nothing is read, and the build names them. An object whose
  second slot no face uses is refused its surface too, since the slots are
  read and not the faces: remove the slots it does not draw with, or give
  them all one material. A boolean modifier whose materials are set to
  Transfer adds its cutter's material to the object it cuts.
- **A Principled BSDF lacking one of the nine inputs** by its Blender 4.0
  name, as an older Blender's does: nothing is read, and the build names
  the inputs and Blender's version.
- **A value a surface refuses**, a coat weight above 1 set through
  Blender's Python: nothing is read, and the build gives the refusal.
- **A material Blender could not read**: nothing is read for the parts that
  hold it, the build says why, and the other materials of the file are
  read.

The warning is said on every build that shows the file's surface, whether
or not Blender ran in it, once per part, so a part opened tomorrow on an
unchanged file still says why it shows what it shows. It is not said when
Python takes the file's place.

What takes the file's place
---------------------------

Anything written in Python about the part's surface is its surface instead
of the file's:

- a ``color`` written in the class body, a ``Color``, a ``SurfaceMaterial``
  or a colour string;
- a ``color`` computed by a property, a surface chosen by ``when``
  included;
- a colour assigned to the part's ``color``, as ``self.color =
  Color('#e1e5de')`` in an ``__init__``;
- a ``SurfaceMaterial`` declared on the class under any name.

``color = None`` in the class body gives the part no surface at all, so it
shows its assembly's look, or none, as any part without a look. Assigning
``None`` to the part's ``color`` is no declaration, and the file's surface
stays. A ``Material`` declared on the class lies beneath whichever surface
the part shows, as for any part, and what passes through is the product of
both: the file's glass over a declared opaque material lets nothing
through.

A part showing its file's surface has a look of its own, so an assembly's
look does not reach it: a painted assembly paints those of its Blender
parts whose objects have no material, and not the others.
