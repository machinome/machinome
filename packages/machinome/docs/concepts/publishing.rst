What a build publishes
======================

.. needs:: none

Every command that loads a model, ``build``, ``develop``, ``test``,
``snapshot``, ``export``, goes through one pipeline: the tree is
enumerated, every part's artifact is brought current, and a document is
published that names them all. This page states what that document is,
which version it declares, and what the viewer must be to read it.

The build directory
-------------------

``_build/`` (``SOLID_BUILD_DIR`` moves it; a named model builds in
``_build/<name>/``) is written directly and holds, per node,
``<script>-<uniq_id>.stl``, plus ``.brep`` for a B-rep node, ``.dxf``
for a sheet part, ``.marking-<name>.stl`` per declared marking, and the
``.scad`` of OpenSCAD-family parts (a ``Solid2Node``, an ``OpenScadNode``),
which OpenSCAD renders their STL from and which the part keeps: a build keeps
every file a part of the tree declares, by that declaration. No other
``.scad`` is a build's: ``build`` and ``develop`` write none for an
assembly, a fusion, a flexible part or any other part. Artifacts of
different parameter sets coexist. Each artifact is written whole or not at
all, every artifact a document names is in place before the document, and
a successful publication sweeps files the document no longer references
and no part keeps; every successful build, its document changed or not,
removes a file published for one process's own use, such as the root
``.scad`` an interrupted OpenSCAD snapshot left. Builds of one project
serialize on an advisory lock beside the build directory.

``viewer.json`` is the document. ``errors.json`` is written, atomically,
on a failed build and removed after the next successful one; a failed
build after a success may leave a partially updated model beside it.
``machinome build`` exits 0 when the model built or was current, 66 when
the reference resolves to nothing, and another nonzero status when the
build failed.

The document
------------

``{format: "machinome-export", version, animation: {fps, frames, loop?},
drivers, instructions, controls?, states?, bindings?, program?, clocked?,
root, pieces, source?}``, where ``source`` is written by ``machinome
export`` alone (see `An export`_). Each tree node carries ``name``, ``type``, ``color``,
``mtime``, ``operations``, and either ``children``, a rigid node's
``model`` path with its ``piece`` id (plus ``markings`` when it declares
any), or a flexible leaf's ``flexible`` shape specification. Operations
serialize as ``['r', angle, axis]`` and ``['t', vector]`` with raw
expressions: a symbolic ``$t``, a qualified driver id, or under a running
root a banked coordinate's id. ``bindings`` is a table of shared
subexpressions the serializer publishes whenever one repeats across the
document. ``drivers``, ``instructions`` and ``controls`` are tables keyed
by qualified id. None of it is hand-authored.

Document versions
-----------------

The version says what a consumer must understand, and the producer
emits the lowest its content needs:

.. list-table::
   :header-rows: 1
   :widths: 12 88

   * - Version
     - Required capability
   * - 1
     - The legacy node-tree schema, without a driver table.
   * - 2
     - Driver and instruction tables; the base document.
   * - 3
     - Flexible parts carried as shape specifications.
   * - 4
     - Shared expression ``bindings``.
   * - 5
     - A running root's compiled ``program`` and coordinate bank.
   * - 6
     - Running laws that read the coordinate they drive.
   * - 7
     - Selected relation blocks in a running program.
   * - 8
     - A clocked machine: ``states``, committing relations and bounds.
   * - 9
     - Explicit running ``Play`` relations for retained clearance.
   * - 10
     - Running relations driven by the root's clock (``time.drives``).
   * - 11
     - Source-timed running dependencies, preserving dwell and landing timing.
   * - 12
     - A retained ``Follow`` between two moving clearance surfaces.
   * - 13
     - A running ``Bound`` whose limit uses finite convex profile contact.
   * - 14
     - A state-selected node color ``{when, on, off}``, with a scalar
       condition and two fixed six-digit hex colors.
   * - 15
     - The conditional ``(C ? A : B)`` in any expression, its condition a
       comparison.
   * - 16
     - A node's look published as ``{base_color, metallic, roughness,
       transmission_weight}``, alone or as a side of ``{when, on, off}``.
   * - 17
     - A look that also carries a coat, ``coat_weight`` and
       ``coat_roughness``, a sheen, ``sheen_weight``, ``sheen_roughness`` and
       ``sheen_tint``, or both.
   * - 18
     - A figure's ``bones``, each with its head at rest and the ``turns``
       its figure gives it, and a part's ``skin`` in place of a ``model``.

The current source publishes every document in version 18, whatever it
holds.

A figure's node (:ref:`blend-figure`) lists every bone of its armature once,
each after the bone it is attached to: its ``name``, its ``head`` in
millimetres in the figure's frame, its ``parent`` as a position in the list,
and its ``turns``, serialized as operations are and sharing the document's
``bindings``. A part of a figure names one file under ``skin``, its mesh at
rest with each vertex's bones and weights, kept once for each object of a
Blender file however many figures wear it.

A node's ``color`` carries its look (:doc:`/howto/materials`): ``null`` when
it has none, the ``#rrggbb`` string when the look is a plain colour, however
it was declared, the look object of four keys for any other look, and
``{when, on, off}`` for a look chosen by state, either side a string or a
look object. A look with a coat, a coat weight above 0, carries
``coat_weight`` and ``coat_roughness`` beside its four keys, and one with a
sheen, a sheen weight above 0, carries ``sheen_weight``, ``sheen_roughness``
and ``sheen_tint``; a look with neither carries its four keys alone. A
document that publishes a coat or a sheen declares 17, otherwise one that
publishes a look object declares 16, otherwise one whose expressions hold
the conditional ``machinome.math.when`` publishes declares 15, and
otherwise one containing a symbolic color choice
declares 14, ahead of all other version rules. Each remains posed when
neither execution payload is present, clocked when it carries ``clocked``,
and running when it carries ``program``; the two payloads together are
invalid. The condition shares placement's expression scope and bindings.
Numeric snapshots containing only resolved hex colors keep their earlier
schema, and a ``when`` whose condition is a plain number publishes only the
value it chose. Viewer API |source_viewer_api|, the source reader, supports
|source_document_versions| (:doc:`/project/status`).

Without a symbolic color choice, a conditional or a look object, a posed model is 2 to 4. A root declaring ``Time.running()`` now publishes 11,
12 when its program carries a ``Follow`` relation, or 13 when a running
``Bound`` uses finite profile contact; older running exports
used 5, 6, 7, 9 or 10 according to their laws.
A tree declaring a ``State``
publishes 8 unless it carries that color choice, a conditional or a look object. Markings and controls are additive within their
version. The bumps from 5 upward are **not** additive: a consumer that
cannot read the declared version refuses the document by name rather
than rendering part of a machine it does not understand.

The viewer
----------

The viewer is the package ``machinome-viewer`` of this repository,
installed through the ``viewer`` extra and reached through the framework's
seam of viewers as the viewer named ``web``, in the framework's own
process: ``machinome develop`` has it serve the build directory and tells
each open page when a build is published, ``machinome export`` copies its
page and bundle, ``machinome snapshot --viewer web`` has it stage and
photograph the model in a headless browser. ``machinome
viewer`` prints the installed package's ``version``, ``apiVersion`` and
``documentVersions``, three separate contracts; a report without
``documentVersions`` means 1 to 4. This manual matches viewer
|viewer_version|, API |viewer_api|, reading |document_versions|.

When the installed viewer cannot read the version a model publishes,
``build``, ``develop`` and ``export`` still publish it and warn once,
naming the version written, the versions the viewer renders and its
package version; the build, the STL files, the tests and ``--no-web`` are
unaffected. ``machinome snapshot --viewer web`` refuses before it
starts the browser, because a capture is a one-shot. The viewer's own
pages state what its panels do for posed, running and clocked documents.

See :doc:`using the viewer </howto/browser-viewer>` for operation and its
:doc:`API reference </reference/viewer/index>` for host integration. This
page does not duplicate those contracts.

.. warning::

   A host that pins its own copy of the viewer bundle must upgrade it
   with the framework. A solid-node 0.5 viewer predates the version gate
   and silently draws only the part of a newer machine it can evaluate.

An export
---------

``machinome export -o export`` writes a self-contained directory:

.. code-block:: text

    export/
    ├── manifest.json
    ├── models/
    ├── index.html
    └── machinome-viewer.js

The manifest and models are the document and its artifacts; the page and
bundle come from the installed viewer package, and ``--no-widget`` omits
them, which is the only way to export without the viewer installed and
the form this manual's committed exports take. ``--fps`` and ``--frames``
govern the ``$t`` timeline of a model without a declared ``Time``;
drivers have no frame grid. An export never freezes a pose.

``--layer KEY`` exports the parts of one layer only, and its manifest then
carries a top-level ``layer`` naming it; :doc:`/howto/show-a-layer` says what
the export keeps and cuts.

When the project is a Git repository with a commit, the manifest records
the revision it was made from in its ``source`` object:

.. code-block:: json

    {"revision": "9c1e0f4b2a7d5e38c6b1f0a9d2e47b35c8a61f02", "dirty": false}

``revision`` is the full hash of the commit checked out at the project
root. ``dirty`` is true when ``git status`` lists anything there when the
export starts: a changed tracked file, or an untracked file the project
does not ignore. A dirty project is exported all the same; ``dirty`` lets
whoever reads the export decide whether it can be traced to that commit.
An export written inside the project is itself untracked unless the
project ignores it, so the next export there is dirty. Outside a
repository, or without ``git`` installed, ``source`` is absent and the
manifest is unchanged. The record adds nothing a viewer reads, so it does
not change the document version.

The page's URL options select an initial state: ``?t=0.25&autoplay=0`` a
paused timeline pose, ``?layout=inspector&sidebar=open`` the assembly
inspector, ``?layout=viewer`` the plain viewer. Timeline time does not
seek a running machine's history or a clocked machine's clock; those are
the JavaScript handles' job, documented with a complete host page in the
guide to :doc:`embedding the viewer </howto/embed-the-viewer>`.
Values there are in native driver units, and declared ranges never clamp.

The framework's :doc:`Sphinx directive </reference/sphinx>` embeds an
export in documentation and completes a widget-less export with the
installed viewer at build time.

Snapshots
---------

``machinome snapshot`` renders one pose to a PNG through a viewer chosen
by name (:ref:`choose-the-viewer`): the OpenSCAD viewer by default, fast
and without a browser, or the browser viewer's headless browser with
``--viewer web`` and a real alpha channel; a project may name its viewer
with ``viewer`` under ``[tool.machinome]``. ``--time`` selects a timeline
fraction, ``--drive`` binds drivers by qualified id, and ``--set`` changes
build parameters instead. Under a running root the image is the untimed
rest pose at those driver values; a state carrying history is not posed
from the command line. Neither viewer falls back to the other. The
OpenSCAD viewer writes the root's ``.scad`` for the pose it draws, has
OpenSCAD draw it, and removes it; the web viewer reads no SCAD. A machine's SCAD text, for any node, is ``scad_code(node)``
from ``machinome.node.openscad.writer``, with the ``openscad`` extra.
