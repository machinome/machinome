Cut parts from sheet
====================

.. needs:: build123d

Some parts are not modelled, they are cut. A panel of plywood, MDF or
acrylic is a flat profile in stock of a known thickness, and what a laser
cutter needs is that profile, not a mesh of the finished part.

Author the profile
------------------

A ``Build123dSheetNode`` implements ``profile()`` instead of ``render()``
and declares the ``thickness`` of the stock:

.. code-block:: python

    from build123d import Circle, Rectangle
    from machinome.node.build123d import Build123dSheetNode

    class Panel(Build123dSheetNode):

        thickness = 6

        def profile(self):
            return Rectangle(50, 50) - Circle(10)

The node's solid is the profile extruded from the XY plane along +Z by
``thickness``; ``render()`` is not an extension point. The part you see
in the viewer, the STL you test against and the file you cut all come
from one authored profile, so they cannot drift apart.

The profile contract
--------------------

A sheet part is one piece: ``profile()`` must produce exactly one planar
face on the XY plane, a single outer boundary with any holes strictly
inside it. Two disjoint faces (author each piece as its own node), a
solid, a curve or a profile on another plane is refused naming the node,
before any file is written. ``profile()`` may return a ``Sketch``, a bare
``Face`` or the ``BuildSketch`` builder itself:

.. code-block:: python

    def profile(self):
        with BuildSketch() as sketch:
            Rectangle(50, 50)
            Circle(10, mode=Mode.SUBTRACT)
        return sketch

The thickness
-------------

``thickness`` is required and positive. As a class attribute it is a
per-class constant; as a constructor argument it reaches the artifact
key like any parameter, so one class covers a panel in two stocks:

.. code-block:: python

    class Panel(Build123dSheetNode):

        def __init__(self, thickness, **kwargs):
            super().__init__(thickness=thickness, **kwargs)

        def profile(self):
            return Rectangle(120, 80)

    thin = Panel(3)
    thick = Panel(6)

Because the thickness is a declared number, the profile can be derived
from it: a slot that receives a tab of the same stock is ``thickness``
wide plus a fit clearance, written once.

The cut file
------------

Every sheet part writes a DXF of its profile beside its ``.stl`` and
``.brep``, under the same name, whenever a build produces them. The DXF
is nominal: the authored profile at model scale in millimetres, circles
and arcs written as arcs rather than tessellated, so a hole reaches the
cutter as a hole. ``dxf_file`` is its path.

Deliberately not covered: kerf compensation (the ``.brep`` keeps the
exact profile, so an offsetting exporter remains possible), importing a
profile from SVG or DXF, engraving, material and process metadata, and
nesting several parts onto one sheet.

A sheet part has B-rep geometry. It fuses exactly with CadQuery and
build123d parts, needs no OpenSCAD, and may declare tessellation precision
for its STL as any B-rep leaf may (:doc:`imported-parts`); the DXF comes from the
nominal profile, not from the tessellation.

Fold a part from sheet
----------------------

A part bent from sheet steel is authored as the folded part, and
Machinome derives from it both the solid and the flat blank a cutter
cuts before a press brake folds it.

``Build123dBentSheetNode`` is experimental. It folds and unfolds with
build123d's sheet-metal operations, first released in build123d 0.14,
which needs OCP 8.0; Machinome declares build123d 0.10 on OCP 7.8, and
neither its dependencies nor any extra installs what a bent sheet needs:
moving an environment to build123d 0.14 on OCP 8.0 is its owner's own
step. No part has been produced from it, no cutting or bending software
has read its flat file, and the framework's continuous integration,
which runs the declared kernel, does not fold a sheet.

On the declared kernel
~~~~~~~~~~~~~~~~~~~~~~

Where build123d is the version Machinome declares, a project that
imports a sheet-metal name at the top of its module, as both examples
below do, stops at that line with build123d's own message:

.. code-block:: text

    ImportError: cannot import name 'BuildSheet' from 'build123d'

That is the declared build123d lacking the sheet-metal operations, not a
fault of the project. A module that defines a bent sheet before importing
any of them stops at the class statement instead, with an
``ImportError`` that names the class, the versions a bent sheet needs and
the versions it found. Importing ``machinome.node.build123d`` and every
other class of it work as before.

Write the folded part
~~~~~~~~~~~~~~~~~~~~~

``render()`` returns the folded part in either of build123d's two modes.
In Builder mode it returns the ``BuildSheet`` builder the sheet was
folded in, which carries the sheet's thickness, K-factor and reference
surface:

.. literalinclude:: bent_sheet/hood_builder.py
   :language: python

In Algebra mode it returns the folded sheet, a build123d ``Shell``, which
carries none of those. The class then declares one
``SheetMetalParameters`` object, under any name, and passes that same
object to every sheet-metal call it makes:

.. literalinclude:: bent_sheet/hood_algebra.py
   :language: python

Machinome finds the declared object by its type, through the class's
bases and plain mixins as ordinary attribute lookup does; a subclass that
binds the name to anything else no longer declares it. Nothing can tell
from a folded ``Shell`` which parameters it was folded with: a call given
another object can build a valid part of another bend radius, with no
error, so pass the declared one everywhere. A thickness that is one of the
part's own build parameters belongs in Builder mode, where it is stated
inside ``render()``.

The bend radius belongs to each fold, as the ``radius`` of ``flange`` or
``bend``; one part may hold folds of different radii, and the node
declares nothing about them.

A bent sheet is refused, naming it, before any file is written, when:

- its class declares two ``SheetMetalParameters`` objects (when the class
  is defined);
- ``render()`` returns a builder and the class declares an object, since
  the two could disagree;
- ``render()`` returns a ``Shell`` and the class declares none;
- the builder holds no sheet, or one sheet per placement of a builder
  given several: one bent sheet is one piece;
- ``render()`` returns anything else, a solid included: the node makes the
  solid itself;
- build123d cannot thicken or unfold the sheet, such as a box whose faces
  meet with no bend between them; its own message is quoted.

The solid and the flat file
~~~~~~~~~~~~~~~~~~~~~~~~~~~

The node's solid is the sheet thickened by build123d, with the ``.brep``
and ``.stl`` of every B-rep part. Its flat is the sheet unfolded by
build123d, written beside them as one DXF 2013 file in millimetres, at
1:1 and with no kerf. A layer's name is its only meaning; each layer's
colour only helps a viewer:

``CUT``
    Every line the cutter follows: the outline and the holes, a round
    hole as a circle. No line marks where a bend meets a flat.

``BEND_UP`` and ``BEND_DOWN``
    The centre line of each bend, on ``BEND_UP`` when it folds toward the
    viewer with the flat seen from above, on ``BEND_DOWN`` when it folds
    away.

``NOTES``
    Text only: beside each bend line its angle, how far the sheet turns
    from flat, and its inside radius, such as ``90° R1``; below the flat,
    ``Thickness 1 mm, K-factor 0.5``, because the size of the flat depends
    on both. An angle is written to at most two decimals and a length or
    the K-factor to at most three, without trailing zeros:
    ``22.5° R12.5``, ``Thickness 0.8 mm, K-factor 0.44``.

Cut from ``CUT`` alone: the notes lie on the part. A part with no bend is
the same file with its outline and the thickness line.

The flat is written only when it is not current, and kept by a build
like the STL. Its path is the one ``kept_artifacts()`` returns:

.. code-block:: python

    flat_file, = hood.kept_artifacts()

Deliberately not covered: a bent sheet on another backend, kerf, bend
deduction tables, a K-factor per material, nesting and tooling.
