Reuse a part from a STEP, STL or Blender file
=============================================

.. needs:: step, stl, blender

Plenty of the parts a machine needs are not yours to model in code: a
bought bearing published as STEP, a bracket someone shared as an STL, a
whole vendor assembly, a body panel shaped in Blender. Three leaf kinds
bring such files into a project as ordinary parts, and one command
scaffolds an assembly from a STEP document's structure.

.. _stl-import:

A part from an STL
------------------

Commit the ``.stl`` beside the module that declares it, and name it:

.. code-block:: python

    from machinome.node.stl import StlNode

    class Bracket(StlNode):

        stl_source = 'bracket.stl'

That is the whole declaration for a well-behaved file. ``render()`` is
not an extension point; the part is the mesh. The node materializes its
own artifact from the file, and that artifact is what the assembly, a
fusion, the viewer, the export and the tests all see. Two things make it
stale, and both are tracked: the file, and the module that declares the
node, because ``adjust()`` below can change the geometry.

The file belongs to the project. A source that resolves, symbolic links
followed, outside the project root (the directory holding the
``pyproject.toml`` that declares the project) is refused when the node
is constructed, naming the class, the attribute, the resolved path and
the root, whether the file is there or not. This holds for every source
declaration on this page, however its path is computed.

Watertight, or knowingly not
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A mesh with holes in its surface encloses nothing, so an open mesh fails
the build naming the file and the defect, and no artifact is written:

.. code-block:: text

    Bracket: /home/me/rc-car/parts/bracket.stl is not watertight --
    3 open edges leave the surface unclosed, so the mesh encloses no
    solid. Repair the mesh, or declare `require_watertight = False` on
    Bracket to admit it knowingly.

Nothing is repaired for you. If the mesh is known to be open and wanted
anyway, say so with ``require_watertight = False``. The flag governs
admission only; it never changes geometry.

A body from a pack
~~~~~~~~~~~~~~~~~~

A print pack holds several parts in one file. Declare which body the
node is:

.. code-block:: python

    class Wheel(StlNode):

        stl_source = 'pack.stl'
        body = 0

``body`` indexes the file's connected components, ordered by centroid
(x, then y, then z), which reads roughly as plate order. A node that
omits it on a multi-body file fails with the pack's inventory, one line
per body with its centroid, bounds and volume, so the failure is the
discovery tool. Extraction keeps the file's coordinates; placing the
body is the assembly's job.

Correcting a mesh
~~~~~~~~~~~~~~~~~

Downloaded meshes arrive in inches, upside down, or far from the origin.
Corrections are code: implement ``adjust()``, which receives the selected
body as a `trimesh <https://trimesh.org/>`_ mesh and returns the
corrected one.

.. code-block:: python

    class Bracket(StlNode):

        stl_source = 'bracket.stl'

        def adjust(self, mesh):
            mesh.apply_scale(25.4)
            mesh.apply_translation(-mesh.centroid)
            return mesh

Whatever the hook returns is what the artifact holds, and what the
watertight gate judges.

What a mesh costs
~~~~~~~~~~~~~~~~~

An ``StlNode`` is a mesh, and it makes any fusion holding it a mesh
fusion: the fusion is unioned by the mesh engine, on meshes. Assembling
imported parts without fusing them costs nothing extra. Mesh-only is the
doctrine for imported STLs: a mesh is not a boundary representation, and
rebuilding one from triangles guesses at intent. Model the part in a CAD
backend if you need it as a B-rep.

.. _blend-import:

A part from a Blender file
--------------------------

A surface shaped in Blender, a wing, a fairing, a sculpted handle, stays in
Blender: commit the ``.blend`` and declare the object that is the part.
The mesh is derived from the file by the build, so no exported STL is
committed beside it and none goes stale.

.. code-block:: python

    from machinome.node.blender import BlenderNode

    class Wing(BlenderNode):

        blend_source = 'single.blend'

    class Top(BlenderNode):

        blend_source = 'trio.blend'
        blend_object = 'Centre  •  block'

``blend_source`` is relative to the declaring module, or absolute, and
the file must lie inside the project, as an STL's must. ``blend_object``
names one object by its name in Blender, exactly, spaces and punctuation
included. A file whose scene holds exactly one mesh object that renders
needs no ``blend_object``: that object is the part, whatever else the file
holds (cutters hidden from the render, a camera, lights).

Blender reads the file
~~~~~~~~~~~~~~~~~~~~~~

The part is evaluated by Blender itself, which the node finds as the
``blender`` command on ``PATH`` and runs in the background, with its
factory settings, only when the part is stale. A build whose parts are
current, and importing, declaring and constructing a node, need no Blender
at all. The node is measured with Blender 4.0.2. Without a ``blender``
command, a stale part fails its build saying so, and nothing is written.

One run of Blender reads the whole file, every mesh object that renders,
and is shared by every part of that file the build makes, so a file of many
parts costs one run, not one per part; a part naming an object that does
not render may need one more. A file is read again when it has changed, and
a part whose artifact is current never triggers a read.

What the part is
~~~~~~~~~~~~~~~~

The part is the object as Blender's viewport evaluates it: every modifier
enabled for the viewport applied at its viewport settings, at the file's
current frame, where the object sits in the scene (its location, rotation
and scale applied), Z up, with no axis conversion. When a modifier's
viewport and render settings differ, a subdivision's levels for example,
the viewport's are the part's, as Blender's own STL export gives.

Lengths arrive in millimetres through the scene's unit scale: one Blender
unit is ``1000 × scale`` millimetres, rounded to six significant digits, so
a scene set to millimetres (scale 0.001) comes through unchanged. A file
with Blender's default units, metric at scale 1.0, is in metres: its
0.02 m cube arrives as 20 mm. A file whose unit system is ``None`` has no
lengths: its coordinates are taken as millimetres as they stand, and its
unit scale is not read.

Selecting an object
~~~~~~~~~~~~~~~~~~~

A file holding several mesh objects that render, or none, and no
``blend_object``, fails the build with the file's inventory, as does a
``blend_object`` the scene does not hold and a named object that is not a
mesh. The inventory is one line per object of the scene, by name, with its
type, whether it renders, its modifiers in stack order and, for a mesh, its
bounds in millimetres:

.. code-block:: text

    Shelf: /home/me/rc-car/parts/trio.blend holds 3 mesh objects that
    render, so Shelf must say which one it is. Declare blend_object =
    '<name>' naming one object of this inventory:
      'Centre  •  block': MESH; renders; modifiers SUBSURF; bounds ...
      'Cutter': MESH; does not render; no modifiers; bounds ...
      'Front  •  block': MESH; renders; no modifiers; bounds ...
      'Guide': CURVE; renders; no modifiers
      'Rear  •  block': MESH; renders; no modifiers; bounds ...

A named object is the part whether it renders or not. An object disabled
in the viewport, by its own switch, its collection's, or its collection
excluded from the view layer, is refused: Blender does not evaluate its
modifiers, and its bare cage would be a wrong part. Enable it in the
viewport and save the file. An object that evaluates to no triangles is
refused too.

Correcting and admitting
~~~~~~~~~~~~~~~~~~~~~~~~

``adjust()`` and ``require_watertight`` are the STL section's: the hook
receives the evaluated object as a trimesh mesh in millimetres and returns
the corrected one, and a mesh that is not a closed solid fails the build
naming the file, the object and its open edges, unless the node declares
``require_watertight = False``. A part mirrored for the other side of a
machine is one class with a build parameter and a mirroring ``adjust()``.

What makes the part stale
~~~~~~~~~~~~~~~~~~~~~~~~~

The ``.blend`` and the module that declares the node, with the project
modules it imports, are the part's tracked sources: saving the file in
Blender, or editing ``blend_object`` or ``adjust()``, rebuilds the part on
the next build, and moving the file's modification time without changing
its bytes does not. Nothing outside them is tracked: installing a new
Blender does not rebuild a current part, nor does editing a library the
file links; remove the build directory to rebuild against a new Blender.

The file's scripts never run
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Blender runs with the file's Python disabled, so no script a ``.blend``
carries is run. A file for which Blender reports Python it did not run, a
script registered to run when the file opens or a driver whose expression
needs Python, is refused naming what Blender reports: without its Python
the part could differ from what Blender shows its author. Remove the
script, or rewrite the driver as an expression Blender evaluates without
Python (``var * 2`` over a driver variable, rather than reading ``bpy``),
and save the file.

A mesh, as an STL is
~~~~~~~~~~~~~~~~~~~~

A ``BlenderNode`` is a mesh: it has no B-rep geometry, and a fusion
holding one is a mesh fusion, as for an STL. The node reads one mesh
object: not a curve, text or other object that is not a mesh, not several
objects as one part, and not another animation frame or shape key than the
file's own. An object on an armature is one rigid part, in the pose its file
is saved in; to bend it, make it a part of a figure (:ref:`blend-figure`).

The same run of Blender reads the object's material, and the part shows it
with nothing written in Python: its colour, metal, roughness, glass, coat
and sheen. What is read, what the build says when the file holds what a
part cannot show, and how a colour written in Python takes the file's
place are in :ref:`blend-surface`.

.. _blend-figure:

A figure that bends
~~~~~~~~~~~~~~~~~~~

A person shown at a machine is one surface, and bends. Model the body in
Blender with an armature, dress it with other objects on the same armature,
and declare a ``FigureNode``: its parts are ``BlenderNode``\ s of one file,
and the bones it turns are declared by the names they have in Blender.

.. code-block:: python

    from machinome.motion.ports import RotationalPort
    from machinome.node.assembly import AssemblyNode
    from machinome.node.blender import BlenderNode, Bone, FigureNode
    from machinome.simulation import Driver

    class Body(BlenderNode):
        blend_source = 'worker.blend'
        blend_object = 'Body'

    class Shirt(BlenderNode):
        blend_source = 'worker.blend'
        blend_object = 'Shirt'

    class Worker(FigureNode):
        lift = RotationalPort()

        body = Body()
        shirt = Shirt()

        arm = Bone('upper_arm.L')
        hand = Bone('hand.L')

        def simulate(self):
            self.arm.rotate(-self.lift.value, (0, 1, 0))

    class Shop(AssemblyNode):
        raised = Driver(default=0.0, range=(0.0, 90.0))

        lever = Lever()
        worker = Worker()

        def simulate(self):
            self.worker.lift = self.raised

A figure is declared, placed, named, coloured, put on layers and given
ports and parameters as an assembly is, and its parts show their materials
as any Blender part does. Several people may stand over one file, each with
its own colours and its own pose: the body's geometry is kept once.

**A turn** is ``bone.rotate(angle, axis)``, in degrees, by the right-hand
rule, through the bone's head. The axis is a direction in the figure's own
frame as it stands at rest, never the bone's own axes. The bones attached to
the bone follow it, two turns of one bone apply in the order two turns of a
part do, and a bone the figure does not declare goes with the one it is
attached to. A figure turns its bones in its own ``simulate()`` and nowhere
else: what moves them comes in through its ports, as ``lift`` does here.

**A figure is not a part of the machine.** None of it is a piece to
manufacture, and the checks a test makes over a whole machine, such as
``assertNoSolidInterference``, pass it by, so a hand closed on a lever is no
collision. A test asks about the hand by name. ``bone.mesh`` is the piece of
the posed body, garments included, that the bone carries: a closed mesh in
world coordinates. A part's ``mesh`` is the whole part as it is posed, and
an assertion given the part measures that:

.. code-block:: python

    import numpy as np

    from machinome.simulation import ScenarioTest

    class ShopTest(ScenarioTest):
        node = Shop
        meshes = True

        def test_the_raised_hand_is_at_the_lever(self):
            sim = self.simulation()
            sim.signal('raised', to=90, duration=1)
            sim.run(1)

            hand = self.node.worker.hand.mesh
            gap = hand.centroid - self.node.lever.mesh.centroid
            self.assertLess(np.linalg.norm(gap), 40)
            self.assertIntersecting(self.node.lever, self.node.worker.shirt)

**What the file must hold.** A figure bends by one rule, the mean of its
bones' motions by each vertex's weights, the four largest of them, and a
file Blender would bend by another rule is refused, naming the part, the
object and the setting. Before saving it:

* Put every object of the figure on one armature, each by one Armature
  modifier, enabled in the viewport, that names it.
* Keep the Armature modifier last: a Subdivision or any other modifier the
  viewport shows goes above it.
* Leave the modifier's Vertex Groups on, and its Preserve Volume, Multi
  Modifier and own Vertex Group off.
* Give every vertex a weight on a bone whose Deform switch is on.
* Leave the bones that move the body at one segment, without Envelope
  Multiply.
* Close each object, as any Blender part, or declare
  ``require_watertight = False`` on it.

The figure stands as the armature stands at its rest position (**Object
Data, Skeleton, Rest Position** shows it), so model the body in the pose the
figure is to have before a bone turns. The pose the file was saved in, its
actions, constraints and limits are not read. Faces shaded smooth in Blender
are drawn smooth, flat ones flat, and sharp edges stay sharp.

**What a figure does not do.** It plays no animation from the file and has
no inverse kinematics: your ``simulate()`` computes the angles. A bone turns,
and is not moved or scaled. A figure holds ``BlenderNode`` parts alone, and
none with a marking or an ``adjust()``; a tool in the hand is a part of the
machine, placed by the machine. The same ``BlenderNode`` class outside a
figure is the rigid part it always is, as the file is posed.

.. _step-import:

A part from a STEP document
---------------------------

STEP is what every CAD package and every vendor publishes, and a STEP
product is a boundary representation the moment it is read. ``StepNode``
has B-rep geometry: ``shape()``, the ``.brep`` artifact, B-rep fusion, the
spatial assertions and tessellation precision all come for free, with no
external tool.

.. code-block:: python

    from machinome.node.step import StepNode

    class Bracket(StepNode):

        step_source = 'vendor/bracket.step'

``step_source`` is relative to the declaring module, or absolute; either
way the document must lie inside the project, as an STL's must.

Selecting a product
~~~~~~~~~~~~~~~~~~~

A STEP document is a tree of named products. ``part`` names the one this
node is:

.. code-block:: python

    class Gearbox(StepNode):

        step_source = 'vendor/gearbox.step'
        part = 'Output_Shaft'

A file with exactly one candidate product, one part alone or one part
wrapped in an assembly root, needs no ``part``. A document with several
candidates and no ``part``, or a ``part`` the document does not have,
fails with the document's inventory: one line per product with its kind,
occurrence count, solid count, bounds and volume. A sub-assembly is a
selectable product too, arriving with its components at their internal
placements.

Exporters often give several distinct products one generic name.
Naming a shared name fails describing every match with an index;
declare ``part_index`` beside ``part`` to choose, 1-based, in document
order.

The part arrives in its own frame
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A selected product's geometry is its own, unplaced shape, never an
occurrence's located copy. Placing it is your assembly's job, with the
same operations as any node. To take the placements from the document
itself, see ``import-step`` below.

Correcting and admitting
~~~~~~~~~~~~~~~~~~~~~~~~

``adjust()`` receives the selected product as a CadQuery ``Shape`` and
returns the corrected one. A product that holds no solid after
``adjust``, faces only, fails the build naming what it does hold; there
is no admission flag, because a face-only B-rep would break every fusion
and volume assertion. If a vendor published bare surfaces, sew them
knowingly:

.. code-block:: python

    from machinome.node.step import solids_from_faces

    class Battery(StepNode):

        step_source = 'vendor/robot.step'
        part = 'Battery'

        def adjust(self, shape):
            return solids_from_faces(shape, tolerance=0.05)

``solids_from_faces`` sews within the tolerance and wraps each closed
shell in a solid. It does not guarantee the shells close or that the
tolerance is right for this file. A subclass that declares no ``color``
takes the product's colour from the document, converted from linear RGB
to the sRGB hex the project writes everywhere else.

Reading a document is the expensive part, fourteen to seventeen seconds
measured on a 35 MB vendor assembly. A document is read at most once per
file per process and shared by every node selecting from it; a node whose
artifacts are current never triggers a read.

.. _tessellation-precision:

Tessellation precision
~~~~~~~~~~~~~~~~~~~~~~

Every B-rep leaf writes its STL by tessellating its solid, and may
declare how finely:

.. code-block:: python

    class OutputShaft(StepNode):

        step_source = 'vendor/actuator.step'
        part = 'Output_Shaft'
        angular_deflection = 0.5

``linear_deflection`` (mm, default 0.1) bounds the distance between the
mesh and the surface; ``angular_deflection`` (radians, default 0.1)
bounds the angle between adjacent facet normals. Vendor geometry is
fillets and threads, and 0.1 radian over such a part costs an order of
magnitude for surface a viewer cannot see: the shaft above measured
19.9 MB at the default and 1.8 MB at 0.5. Only the mesh changes; the
``.brep`` and ``shape()`` are identical whatever is declared. A coarser
mesh moves the mesh engine's verdicts and changes the printed-piece id,
and never touches the B-rep engine. A fusion declares its own precision and
does not inherit a child's.

Scaffold an assembly from a STEP document
-----------------------------------------

.. code-block:: bash

    $ machinome import-step vendor/robot.step --into robot --model robot

reads the document's assembly structure and writes two files of
project-owned source: ``parts.py``, one ``StepNode`` subclass per part
product, and ``assembly.py``, one ``AssemblyNode`` per assembly product,
declaring one child per occurrence and a ``render()`` that places each at
the document's own transform. Every generated class is a product, never
a name, so a shared name gets a ``part_index``. The generated model is a
machine at rest: no driver, no ``simulate()``. Which joints move is a
design decision you make in the source the command hands you.

The command never overwrites, refuses a document with a mirrored or
scaled placement, and prints the manifest line to add rather than editing
``pyproject.toml``. :doc:`/reference/cli` has its options.
