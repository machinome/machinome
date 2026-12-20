===============
Troubleshooting
===============

.. needs:: viewer

The page is blank or the model does not load
================================================

Serve the document over HTTP/HTTPS, not ``file://``. Check the browser's
network errors for the manifest, bundle and model paths. A document served
under a subdirectory needs its models beside it (or a correct ``baseUrl``).
Give the mount container a nonzero height and ensure WebGL is available.
A custom host must catch and display mount failures; see
:doc:`/howto/embed-the-viewer`.

The viewer is missing or stale
==============================

Run ``machinome viewer describe`` in the same environment as the framework.
For a source checkout, install the locked frontend dependencies and rebuild,
from the repository's root:

.. code-block:: console

   npm ci
   npm run build --workspace packages/machinome-viewer/machinome/viewer/web/widget

The package rebuilds a stale source bundle on lookup, serve or capture only
when the build tools/dependencies already exist. It never installs npm
dependencies automatically. A failed rebuild refuses the stale artifact and
prints a remedy. Installed distributions carry their bundle and need no npm.

An unsupported document version is reported
===========================================

Compare the model's version with ``documentVersions`` in the viewer report.
Install a matching viewer and regenerate any export that still carries an old
bundle. Editing the document's version number does not add the missing
runtime capability. See :doc:`compatibility`.

Time or a driver appears to do nothing
===========================================

The 0–1 timeline is not elapsed simulation time. For a running model, call
``run().move()`` and advance ticks; for a clocked model, call
``machine().move()``. ``setDriver()`` changes the posed driver table, not
those retained banks. Use qualified IDs from the declarations and distinguish
native driver values from design-unit movement requests.

A running request's promise completes when the command retires, not when it
is queued. Awaiting it while the run is paused, without advancing ticks,
can wait indefinitely. The built-in panel starts the run automatically;
a custom host must call ``start()`` or ``step()``. See :doc:`running`.

The development page says the model is stale
================================================

An offline banner means the reload connection is unavailable. Check that the
framework development process and viewer server are still running on the
expected port. A build-error overlay reports the producer's error, while
the last model stays mounted. Fix the build rather than mistaking the old
geometry for the new result.

A snapshot fails
================

Install the snapshot extra **and** Chromium in the environment executing the
command. Check that staging contains ``viewer.json`` and every model it names.
Use ``--time 0`` for a running document. A clocked elapsed state cannot be
selected with ``--time`` either. Camera arguments beginning with a minus sign
are easiest to pass with ``=`` (for example, ``--view=-80,60,40,0,0,0``).
Capture errors go to standard error and exit nonzero; see :doc:`cli`.

The sidebar or controls do not fit
======================================

Collapse the sidebar, widen the container, or set the documented inspector
CSS variables. The operating panel scrolls independently. For a completely
custom panel, set ``driverControls: 'none'``; this does not disable declared
part gestures. Set ``partControls: 'none'`` separately if needed. See
:doc:`layouts` and :doc:`mount`.

A layer is refused
==================

A document whose ``layers`` are malformed is refused by name before anything
is drawn, because showing part of a machine as one of its layers would be a
false picture. The refusal names the document and says which of these it is:
``layers`` is not a list; an entry is not an object, declares no key or no
label, or repeats a key; a node's ``layers`` is not a list of keys, holds an
entry that is not a string, or names a key twice; or a node names a layer the
document's ``layers`` does not list. A document's top-level ``layer`` is read
the same way: it is refused when it is not a non-empty string (*the document's
"layer" is not a key*) and when it names a key the document's ``layers`` does
not list, or the document has no list (*the document's "layer" names "x", which
the document's "layers" does not list*). It is a producer error: publish the
model again with the framework that produced the document.

:js:meth:`ViewerHandle.show` refuses a string, ``undefined`` and a layer whose
key the document does not declare, by name: *show() takes a layer from layers()
or layer(key), or null* for a string, *Unknown layer 'x': this document
declares the layers a, b* otherwise. The refusal changes nothing and notifies
nobody. :js:meth:`ViewerHandle.layer` refuses an unknown key the same way. A
layer shown before a republish stays shown while the new document still
declares its key, and the whole machine is shown when it does not.

If rows of the navigator are dimmed and no one hid them, a layer is shown: see
:doc:`layouts`.

.. _viewer-app-refusals:

The model's app is not shown
============================

Where a model's own app cannot be shown, the viewer draws the model and a
notice over it reading *This model's app is not shown:* followed by the
reason, also written to the browser's console; no automatic panel takes the
app's place. The reasons:

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - The notice ends
     - What it means
   * - the producer's own sentence
     - The app could not be built when the model was published. The sentence
       names the declaration and why; the framework's build log has the same
       line. Fix the app and publish again.
   * - ``<file> could not be loaded (<status or error>)``
     - The app's script or stylesheet named by the document is not beside it,
       or the server refused it. Publish the whole build or export directory.
   * - ``<file> is not an app this viewer can start (<what it sent>)``
     - The script ran but did not announce an app this viewer can start:
       a hand-made script, or a bundle from a different viewer.
   * - ``it failed as it started: <message>``
     - The app threw as it started.
   * - ``it failed as it rendered: <message>``
     - A component of the app threw while it rendered.
   * - ``it places no <Viewport/>, so the model would not be seen``
     - The app rendered without the picture. Render ``<Viewport/>`` once.
   * - ``this model is not a clocked machine; ...``
     - ``useMachine()`` or ``usePlay()`` was used on a posed or running model.
   * - ``this model is not posed; ...``
     - ``usePose()`` or ``usePlayer()`` was used on a clocked or running model.

A document whose ``app`` record is malformed is refused as a whole, naming the
record.

When the model is published, the viewer bundles the app with its own build
tool and its own React. The bundling is refused, by name and writing nothing,
for:

* an import of anything but the app's own files, ``react``, ``react-dom`` and
  ``@machinome/viewer/app``, naming the import;
* a file read from outside the project, naming the file;
* source that does not build, with its file, line and column;
* a viewer installed without the toolchain that bundles an app: in this
  release an app is bundled only from a source checkout of the machinome
  repository with its JavaScript dependencies installed;
* a source checkout whose JavaScript dependencies are not installed, naming
  them; install them with ``npm ci`` at the checkout's root, as
  `The viewer is missing or stale`_ shows;
* no Node.js on the ``PATH``.

Nothing is ever installed on the way.
