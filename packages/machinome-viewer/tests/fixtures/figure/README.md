# Standard-produced figures

This export was produced by the ordinary
`machinome.core.export.export_node(widget=False)` path from
[`blend_project/workshop.py`](../../../../machinome/tests/blend_project/workshop.py)
by [`blend_project/export_fixtures.py`](../../../../machinome/tests/blend_project/export_fixtures.py),
which writes the Blender file first. The viewer consumes its unchanged JSON,
its real STL file and its `.skin` files, and needs no Blender. The document
declares version 18: two figures publish `bones`, and their parts a `skin`.

Two people, `smith` and `apprentice`, stand by a `grindstone`, over the same
two objects of one file: `body`, shaded smooth, and `shirt`, shaded flat,
each figure in its own two colours. `raised` lifts the left arm of both and
`bow` bends both at the chest and swings the arm, by a second turn of the
same bone; neither input moves anything but bones. The apprentice does half
of the one and the opposite of the other. `grinding` turns the grindstone at
30 degrees a second. The apprentice's shirt is on the layer `clothes`.

`posed.json` holds three states: at rest, the arms raised, and both people
bowed. For each it has the `inputs` and, under `world`, every vertex of each
figure's part as Python poses it, by the part's path below the root, in the
order of its `.skin` file, in world coordinates, in millimetres.

`receipt.json` records the producer, the document's version and SHA-256, and
that of every file it names, of `posed.json`, of the Blender file and of the
sources. Fixture documents are never patched by the tests that read them.
