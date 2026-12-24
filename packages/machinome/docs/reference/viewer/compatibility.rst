==========================
Versions and compatibility
==========================

.. needs:: viewer

Three version numbers
=====================

This release declares:

* **Package** |viewer_version| — the Python distribution and its bundled
  widget, released with Machinome |release| and numbered with it. The widget is
  not published on npm; it ships inside the Python distribution.
* **Viewer API** |viewer_api| — the browser-host interface/capabilities.
* **Document versions** |document_versions| — model schemas this bundle reads.

API 28 and API 29, the 0.8.0 release, add to what 0.7 declared, with the
same document versions. API 28 adds
:js:meth:`ViewerHandle.partOnScreen` and :js:meth:`ViewerHandle.project`,
which tell a host where any part and any world point stand on screen, and
:js:meth:`ViewerHandle.highlight`, which tints named parts and keeps, dims or
ghosts the rest; and :js:meth:`ViewerHandle.setView` takes an up direction and
a field of view, which :js:meth:`ViewerHandle.view` reports. A host relying on them checks for API 28 or later; a bundle
reporting 27 has none of them. API 29 adds an on-demand mount of a clocked
machine (:js:attr:`ViewerOptions.renderMode`, :ref:`clocked-on-demand`): a
bundle reporting 28 refuses that mount.

A host requiring separately named handles for two ``Turn`` controls on one
part must check the viewer API, not only the document version: the document
schema is unchanged, and an API 26 bundle refuses that pair at load.

Ask the installation rather than inferring compatibility from a package name:

.. code-block:: console

   machinome viewer describe

The JSON's ``version``, ``apiVersion`` and ``documentVersions`` are distinct.
``machinome viewer`` with no verb prints the same report. The browser
bundle exposes ``MachinomeViewer.apiVersion`` and ``MachinomeViewer.API_VERSION``;
each mounted viewer also exposes ``apiVersion``.

The source reader also supports API |source_viewer_api| and document versions
|source_document_versions|. Format 14 carries ``color: {when, on, off}``:
a finite zero condition selects off, any other finite value selects on,
from the same scope as pose. It changes the existing body's visual color,
without emitted light. The ``program`` and ``clocked`` payloads retain their
running and clocked meanings; a document with neither is posed. Older readers
refuse format 14. API 31 reads a document's ``app`` record and shows the
model's own app in place of the automatic panel (:doc:`app`), and adds
:js:meth:`ViewerHandle.onMachineChange` and :js:meth:`MachineHandle.drawing`.
The record is additive within the same document versions: a reader before
API 31 ignores it and shows the automatic panel. API 32 reads a document's
``layers`` and adds :js:meth:`ViewerHandle.layers`,
:js:meth:`ViewerHandle.layer` and :js:meth:`ViewerHandle.show`, a ``layer`` in
:js:meth:`ViewerHandle.navigation` and ``layers`` on each node of
:js:meth:`ViewerHandle.assembly`. The fields are additive within the same
document versions: a reader before API 32 ignores them and draws the whole
machine, and a page that needs ``show`` checks for API 32 or later. API 33
reads a document's top-level ``layer``, the key of the one layer whose parts a
one-layer export holds, and adds :js:meth:`ViewerHandle.exported`. The field is
additive within the same document versions: a reader before API 33 ignores it
and draws the parts the document holds, and a page that needs ``exported``
checks for API 33 or later.
API 34 reads format 15, whose expressions may hold the conditional
``(C ? A : B)`` that ``machinome.math.when`` publishes, its condition a
comparison: only the chosen value counts, and the ``program`` and
``clocked`` payloads keep their meanings. A document declaring less than 15
that holds one is refused, and older readers refuse format 15. API 35 reads
format 16, in which a node's ``color`` may be a look,
``{base_color, metallic, roughness, transmission_weight}``, alone or as a
side of ``{when, on, off}``: the viewer draws its colour, metalness and
roughness, and a part that lets light through as plain see-through
(:doc:`/howto/materials`). A document declaring less than 16 that holds a
look is refused, and older readers refuse format 16. API 36 reads format
17, in which a look may also carry a coat, ``coat_weight`` and
``coat_roughness``, a sheen, ``sheen_weight``, ``sheen_roughness`` and
``sheen_tint``, or both: the viewer draws such a part with three.js's clear
coat and sheen, and every other part as before. A document declaring less
than 17 that holds a coat or a sheen is refused, and older readers refuse
format 17. API 38 reads format 18, in which a figure carries ``bones`` and
its parts a ``skin``: the viewer draws each part bent by the bones as they
are turned, lit as its Blender file is, and answers for it as for any part
(:ref:`blend-figure`). It reads format 18 alone, and older readers refuse
it. API 39 adds ``machine().place(name)``, where the part a joint moves
stands, read from a document's ``places``. The field is additive within
format 18: a document exported before it is drawn as before, and a page that
asks it for a place is told to export the model again.
:doc:`/project/status` records publication state.

Document capabilities
=====================

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Version
     - What the viewer must understand
   * - 1
     - The original node tree and animation expressions.
   * - 2
     - Drivers and instructions.
   * - 3
     - Flexible parts represented as analytic shape specifications.
   * - 4
     - Shared expression bindings.
   * - 5
     - A compiled running program and retained coordinate bank.
   * - 6
     - Running laws reading the coordinate they drive.
   * - 7
     - Selected relation blocks in running programs.
   * - 8
     - A clocked machine with drivers, stored states, events and bounds.
   * - 9
     - Running ``Play`` relations retaining clearance/contact history.
   * - 10
     - Explicit running time drives with independently admitted motion.
   * - 11
     - Source-timed running motion through ordinary chains and selected blocks.
   * - 12
     - Retained ``Follow`` between two certified moving clearance envelopes.
   * - 13
     - A finite, producer-declared convex-profile table and a pointwise
       inclusive-contact flag inside an ordinary numeric running Bound.
   * - 14
     - State-selected node colors, with execution kind selected by payload.
   * - 15
     - The conditional ``(C ? A : B)`` in any expression.
   * - 16
     - A node's look: base colour, metalness, roughness and transmission,
       alone or chosen by state.
   * - 17
     - A look's coat and sheen, beside its four.
   * - 18
     - A figure's bones and their turns, and its parts' bending meshes.

A profile-contact call requires its producer-supplied version-13 table
and returns a numeric contact flag. It does not add a browser-host operation
or certify an entire swept motion.

These are producer-selected schemas, not modes you change by editing a JSON
version field. The viewer accepts current ``machinome-export`` and legacy
``solid-node-export`` family identifiers. It rejects unsupported versions,
unknown flexible technologies/specifications, malformed expressions and
unresolved driver IDs with an explanation. Keep the producer and bundle
compatible; do not remove the version gate to make a document load.

Migrating a host
================

API 20 established the Machinome browser names:

.. list-table::
   :header-rows: 1

   * - Surface
     - Current name
   * - JavaScript bundle
     - ``machinome-viewer.js``
   * - Browser global
     - ``MachinomeViewer``
   * - Declarative mount
     - ``data-machinome-widget``
   * - Layout/sidebar attributes
     - ``data-machinome-layout``, ``data-machinome-sidebar``
   * - Component CSS prefixes
     - ``machinome-nav``, ``machinome-inspector``

Old SolidNode browser globals, mount attributes and CSS aliases are not
provided. Reading a legacy model document does not restore old host names.
API 21 added :js:meth:`ViewerHandle.setView`; API 22 added running ``Play``
execution; API 23 adds explicit running time drives; API 24 preserves determined
source timing, including dwell and landing, through running dependencies.
API 25 adds version-12 two-envelope ``Follow`` execution. API 26 reads
version-13 finite convex-profile contact inside a numeric running Bound.
API 27, the 0.7.0 release, adds separately named handles for two ``Turn``
controls on one part selecting different joints, without changing the
document schema or the ``controls()`` shape. API 26 refuses that pair at
load. API 28 and API 29 are the 0.8.0 release: API 28 adds screen positions
for any part and world point, a reversible highlight, and an up direction and
field of view per view change; API 29 mounts a clocked machine with on-demand
rendering, posed by request and drawn without a frame loop. A host that needs
a feature can check the declared API before using it. Do not assume an old
pinned bundle implements the current manual.

Source-timing migration
=======================

Re-export running models with the corrected producer and use a viewer of
API 24 or later. New running exports declare document version 11 even when an
individual model has only affine motion, version 12 when they carry a
``Follow`` relation and version 13 when a running bound reads profile
contact. An old viewer refuses that version before operation.
Do not lower the version by hand: the payload shape is unchanged, but the
execution semantics are not. Posed, looping and clocked version selection is
unchanged.

Legacy running exports still load in the corrected viewer and use corrected
physics. An old export cannot prevent an old viewer from executing its old
arithmetic. New producer identities include the source-timing generation, so
endpoint-era snapshots refuse restore into re-exported programs. Restart from
the model's initial state and replay the intended commands instead.

Dependency boundary
===================

Machinome builds and publishes models. This package renders their documents,
executes the published mechanical program in JavaScript, and provides the
development/capture processes. It loads no project Python code. Flexible parts are evaluated with the bundled molejo runtime;
they do not require a server-side CAD rebuild for each browser frame.

See the :doc:`framework upgrade guide </project/upgrading>` for changes to
model authoring rather than viewer hosting.
