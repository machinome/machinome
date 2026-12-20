# Standard-produced materials

These three exports were produced by the ordinary
`machinome.core.export.export_node(widget=False)` path from
[`materials_project/model.py`](../../../../machinome/tests/materials_project/model.py)
by [`materials_project/export_fixtures.py`](../../../../machinome/tests/materials_project/export_fixtures.py).
The viewer consumes their unchanged JSON and real STL files. All three
declare document version 16: their parts publish looks under `color`.

`posed` is a cabin seen through its glass, the Pobeda car's need written
as a model: a floor and a seat of steel under paint, a chromed knob, a
front and a rear pane of glass, a pane under window film, a painted
assembly over one undeclared part and one with its own glass, an
undeclared part, a part with a legacy colour string, and a lamp whose lens
is glass, clear when its switch is off and lit `#ffe684` when it is on.
`running` and `clocked` are the same cabin as a running and a clocked
machine; in `running` the knob rides a push rod and is a declared
control, a press that switches the lamp on, and `clocked` counts each
switching on.

`receipt.json` records the producer, each document's version, payload and
SHA-256, each model's SHA-256, and the producer's own values: every part's
published `color`, and the lens's look published numerically with the
switch off, on and off. A part that lets light through is drawn at an
opacity of `1 - 0.9 * transmission_weight`. Fixture documents are never
patched by the tests that read them.
