Bend a part from tube
=====================

.. needs:: build123d

Some parts are bent from one length of round tube: a stand hoop, a frame
rail, a handle. What a tube bender needs is not a mesh of the finished
part but the stock, the length to cut and, bend by bend, how far to feed
the tube, how far to turn it and how far to bend it. A
``Build123dBentTubeNode`` is authored as the tube's centreline and its
stock, and Machinome derives from them both the solid and that table,
written as a bend file beside the part.

``Build123dBentTubeNode`` is experimental. No bender and no bending
software has read its bend file. The file is nominal: it states the
centreline as drawn, with no springback and no elongation. The node runs
on the build123d Machinome declares, installed by ``machinome[build123d]``,
and on build123d 0.14 with OCP 8.0, where a bent sheet folds, so one
project may hold both.

Write the centreline and the stock
----------------------------------

``render()`` returns one ``RoundTube``: the tube's centreline, drawn with
build123d as straight runs joined by tangent circular arcs, and the
stock's outside diameter and wall, in millimetres, by keyword. The
centreline may be a build123d ``Wire``, such as ``FilletPolyline`` makes,
an ``Edge``, a ``Curve``, or the ``BuildLine`` builder it was drawn in.
``FilletPolyline`` draws the corners of a polyline as arcs of one radius,
which is the bend radius:

.. literalinclude:: bent_tube/hoop.py
   :language: python

Machinome sweeps the tube's annular section along the centreline with
build123d's ``sweep``; that is the bent stock. A ``RoundTube`` is only the
three values: it checks nothing when it is made, and the node checks them
when it is built. Because the sizes are values ``render()`` returns, they
may be the node's own build parameters. Solid bar is not tube: the wall
must be thinner than the outside radius, so a bar has no bend file and is
an ordinary part.

Trim and drill it in ``adjust()``
---------------------------------

The bent stock is a tube with square ends. A class that needs more
defines ``adjust(self, tube)``: it receives the bent stock, a build123d
``Part``, and returns it trimmed and drilled, as one solid: a ``Part``,
``Solid`` or ``Compound``, or a ``BuildPart`` builder whose part is one.
The hoop above cuts both feet on the plane it stands on and bores each leg
across. Its centreline runs past the feet by the outside radius times the
tangent of the leg's angle, so the whole end of the tube lies below that
plane and the cut leaves a flat foot; that stock is cut by the saw.

What ``adjust()`` returns, or the bent stock when the class has none, is
the part's solid, with the ``.brep`` and ``.stl`` of every B-rep part. A
plate or other part added to the tube there becomes part of this one solid
and gets no cut file of its own; a welded part that needs its own
manufacturing file is its own node beside the tube in an assembly. An
exception raised inside ``adjust()`` is the project's and reaches you as
it was raised.

A straight tube
---------------

A tube with no bend is the same node with a straight centreline:

.. literalinclude:: bent_tube/spreader.py
   :language: python

The bend file
-------------

The bend file is read from the centreline ``render()`` returned, never
from what ``adjust()`` returns: it is what the bender makes, before the
saw and the drill. It carries nothing ``adjust()`` makes, neither the
angle of an end cut nor where a bore is along the tube; those are read
from the solid. For the hoop above it is:

.. code-block:: text

    Round tube 28 x 2 mm, cut length 2452.8 mm
    feed 1132.152, rotation 0, bend 135, radius 80
    feed 1132.152

and for the spreader:

.. code-block:: text

    Round tube 28 x 2 mm, cut length 1278 mm
    feed 1278

The first line names the stock and the cut length, the centreline's whole
length, the stock drawn past a cut included. Then, in the order the tube
is fed from the centreline's start, one line per bend:

``feed``
    The straight run before the bend: the lengths of consecutive straight
    lines added together, and 0 when two bends follow each other.

``rotation``
    How far, in degrees, the tube is turned about its own axis before the
    bend: the angle from the plane of the bend before it to this bend's
    plane, right-handed about the direction the tube is fed. The first
    bend's rotation is 0; a bend in the same plane turning the same way is
    0, turning back the other way 180, and a bend out of that plane is
    between -180 and 180, its sign by the right-hand rule. A bender's own
    convention may be the opposite sign.

``bend``
    How far the tube turns from straight, in degrees.

``radius``
    The bend's centreline radius, in millimetres.

The last line, ``feed``, is the straight run after the last bend, 0 when
the centreline ends in an arc. Each field is named on its line, so a
person can key the file into a bender by hand. A number is written in
decimals, never with an exponent: an angle to at most two decimals, a
length to at most three, without trailing zeros, so the kernel's
``134.99999999`` is written ``135``.

The file is ASCII, each line ending in a line feed, written beside the
``.stl`` as ``<name>.bend.txt``. It is written only when it is not
current, and kept by a build like the STL. Its path is the one
``kept_artifacts()`` returns:

.. code-block:: python

    bend_file, = hoop.kept_artifacts()

What is refused, and what is not checked
----------------------------------------

A bent tube is refused, naming it, before any file is written, when:

- ``render()`` returns anything but a ``RoundTube``, a solid included: the
  node sweeps the solid itself;
- the outside diameter or the wall is not a positive number, or the wall
  is not thinner than the outside radius;
- the centreline is not a build123d curve or ``BuildLine`` builder;
- the centreline is several separate paths, or closed: a bent tube is one
  length of stock along one open path;
- an edge of the centreline is neither a straight line nor a circular
  arc, such as a spline;
- two consecutive edges meet at an angle with no arc between them: join
  the runs with a tangent arc, as ``FilletPolyline``'s ``radius`` does;
- a bend's centreline radius is not larger than the tube's outside
  radius, so the inside of the bend would cut through itself;
- build123d cannot sweep the tube, or the sweep is not one valid solid;
- ``adjust()`` returns anything but one solid.

Nothing a fabricator decides is checked: minimum straight lengths between
bends, thinning and flattening of the wall, tooling and springback are
for the fabricator. A tube whose runs pass close to each other is not
checked either, and one whose runs cross each other is not caught, since
build123d sweeps it into one solid: crossing, like clearance, is a test of
the project's own.

Deliberately not covered: square and rectangular sections, a table of
points, springback and elongation, and a bent tube on another backend.
