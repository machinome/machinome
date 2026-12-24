==============
A model's app
==============

.. needs:: viewer

A model may carry its own app: a React application kept in the project's
source beside the model, which the viewer shows in place of its automatic
panel. :doc:`/howto/give-a-model-its-app` walks through writing one; this page
is the lookup for what an app imports and what the viewer does with it.

Where an app is shown
=====================

The viewer shows a model's app wherever it would present its own operating
panel: the export page, the ``machinome develop`` page and a host page that
mounts the viewer with the default options. The app takes the place of every
automatic panel (posed, running or clocked), of the instruction buttons and of
the animation bar. A mount with ``driverControls: 'none'`` shows neither the
panel nor the app and requests no file of the app; so does every on-demand
mount, a still taken with ``machinome snapshot --viewer web`` among them. The
handle is whole either way.

The app fills the area the host gave the viewer and places the model's picture
where it renders ``<Viewport/>``. The inspector's sidebar and navigator stay
beside it, the picture can be orbited, declared part controls stay touchable,
and full screen takes the whole app with its picture, the full-screen control
standing in the picture's corner.

The helper
==========

An app imports its own files, ``react``, ``react-dom`` and the helper
``@machinome/viewer/app``, which offers eight names:

.. code-block:: tsx

   import {
     Viewport, useLayers, useMachine, usePlace, usePlay, usePlayer, usePose,
     useViewer,
   } from '@machinome/viewer/app';

.. js:function:: Viewport({className, style})

   A component rendering a ``div`` into which the viewer moves the model's
   picture: the canvas and its corner full-screen control. The app sizes the
   ``div`` through ``className`` or ``style``; the picture takes its size and
   follows it as it grows and shrinks. An app renders one. An app that renders
   none is refused: *it places no <Viewport/>, so the model would not be seen*.

.. js:function:: useMachine()

   Return ``{bank, drawing}`` for a clocked machine: ``bank`` is the
   committed bank, frozen, keyed by qualified ID in native units, as
   :js:meth:`MachineHandle.state` answers it; ``drawing`` is whether a
   transition is being drawn, as :js:meth:`MachineHandle.drawing` answers it.
   While a transition is drawn the bank already stands at its end. It answers
   no layers: :js:func:`useLayers` does, on every model.

   The component re-renders after every change of either, whoever made it: the
   app itself, a script on the host page, the clock's transport, the end of a
   drawing, a republished document. Between two changes it gets the same object
   again. On a model that is not a clocked machine it refuses the app: *this
   model is not a clocked machine; useMachine() reads a clocked machine's bank*.

.. js:function:: usePlace(name)

   Return where the part a joint moves stands, as
   :js:meth:`MachineHandle.place` answers it: ``usePlace('spindle.turn')``.

   The component re-renders each time the part moves, whatever moves it, a
   motor included, and never while it stands still. A component that shows
   one part's place is best a small one, so that nothing beside it renders at
   every frame.

.. js:function:: usePlay()

   Return a function ``play(name)`` that plays the declared instruction
   ``name`` as the panel's button does: one request, its transition drawn over
   the instruction's declared duration. It returns the ``ClockedRequest``; a
   request the machine refuses throws the machine's own error, for the app to
   report where it wants, and changes nothing. On a model that is not a
   clocked machine it refuses the app: *this model is not a clocked machine;
   usePlay() plays a clocked machine's instructions*.

.. js:function:: usePose()

   Return the value of every driver a posed model declares, frozen, keyed by
   the driver's ID, as :js:meth:`ViewerHandle.driver` answers it in native
   units. No value is limited to its driver's range: an app that keeps a
   driver inside its range clamps before it calls
   :js:meth:`ViewerHandle.setDriver`, and reads the declared ranges from
   :js:meth:`ViewerHandle.drivers`.

   The component re-renders after every change of a value, whoever made it:
   the app's own ``setDriver``, a played instruction, a script on the host
   page, a republished document that adds or removes a driver. A played frame
   that moves several drivers renders it once. Between two changes it gets the
   same object again. On a model that is not posed, a clocked machine or a
   running one, it refuses the app: *this model is not posed; usePose() reads
   a posed model's drivers*.

.. js:function:: usePlayer()

   Return a player ``{playing, play, stop}`` for a posed model.
   ``play(name)`` plays the declared instruction ``name`` through
   :js:meth:`ViewerHandle.trigger` and returns a promise that resolves when
   the play ends: to ``'stopped'`` when this player stopped it, by its
   ``stop()``, by a later ``play`` or by the component going away; to
   ``'ended'`` otherwise, when the play landed or another play took its
   drivers over, which it does not tell apart. A sequence of moves reads
   ``if ((await play(name)) === 'stopped') return;``. A new ``play`` stops the
   one this player started before. An instruction the document does not
   declare throws the handle's own error from ``play``, and what was playing
   goes on playing.

   ``playing`` is the name of the instruction this call of the hook started
   and that is still playing, or ``null``. It is ``null`` between two plays of
   a sequence, and a play started elsewhere, through the handle, by another
   component's ``usePlayer()`` or by a script on the page, is not reported.
   The player belongs to the component that called the hook, so an app calls
   it once and passes it down. ``stop()`` stops the play where its drivers
   stand, and the play is stopped when the component goes away, after which
   ``play`` starts nothing and resolves to ``'stopped'``. On a model that is
   not posed it refuses the app: *this model is not posed; usePlayer() plays
   a posed model's instructions*.

.. js:function:: useLayers()

   Return ``{layers, shown, exported, show}`` on any model, posed, running or
   clocked: ``layers`` is what :js:meth:`ViewerHandle.layers` answers, ``[]``
   for a model that declares none; ``shown`` is the layer shown, as the very
   object ``layers`` holds, or ``null`` while the whole machine is shown, so an
   app compares a layer with it by identity and hands it back to ``show`` as it
   is; ``exported`` is what :js:meth:`ViewerHandle.exported` answers, as the
   very object ``layers`` holds, or ``null`` for a whole document; ``show`` is
   :js:meth:`ViewerHandle.show`, refusals included.

   The component re-renders when the list, the shown layer or the exported
   layer changes, whoever changed it: the app, the inspector, a script on the host page, a
   republished document. Between two such changes it gets the same object
   again, so focusing or hiding parts in the navigator does not re-render it.
   It refuses no model. The viewer presents no control for layers, so the app
   makes its own (:doc:`/howto/show-a-layer`).

.. js:function:: useViewer()

   Return the mount's :doc:`ViewerHandle <viewer-handle>`, whole, on any
   model: an app can read the assembly, move the camera, drive a running model
   through its handle, look a layer up by its key with
   :js:meth:`ViewerHandle.layer`, read the drivers' declarations, or subscribe
   to :js:meth:`ViewerHandle.onMachineChange` itself.

An error thrown while the app renders refuses it: *it failed as it rendered:*
followed by the error's message.

An app's stylesheet applies to the whole page it is shown in, the Studio's or
a host's included. Scope its selectors under the app's own root class.

What the reader sees when an app cannot be shown
================================================

When the app cannot be shown, the viewer draws the model filling its area and,
over it, a notice reading *This model's app is not shown:* followed by the
reason; the same sentence goes to the browser's console. No automatic panel is
drawn in the app's place, and the mount completes. The reasons are listed in
:ref:`viewer-app-refusals`. A document whose ``app`` record is malformed is
refused as a whole, naming the record.

When a document is republished, an app whose files are unchanged keeps
running, with its own state; an app whose files changed is replaced, the
picture standing in between; and the panel returns when the document names no
app any more.

The contract an app bundle speaks
=================================

The viewer bundles an app itself, so an app's author writes components and
never this contract; it is stated here for a host that builds its own.

A bundled app is a classic script. As it runs, it dispatches the event
``machinome:app`` on its own element, ``document.currentScript``, with the
detail ``{contract: 1, start}``. After the script loads, the viewer calls
``start(host)`` with ``host = {contract, element, viewport, viewer, refuse}``:
the element the app fills, the picture's element, the mount's handle and a
function ``refuse(reason)``. ``start`` returns a function the viewer calls
when it takes the app away. No global name is claimed, so two viewers on one
page can show two apps.
