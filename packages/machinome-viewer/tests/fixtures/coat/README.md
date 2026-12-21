# Standard-produced coats and sheens

These three exports were produced by the ordinary
`machinome.core.export.export_node(widget=False)` path from
[`coat_project/model.py`](../../../../machinome/tests/coat_project/model.py)
by [`coat_project/export_fixtures.py`](../../../../machinome/tests/coat_project/export_fixtures.py).
The viewer consumes their unchanged JSON and real STL files. All three
declare document version 17: their parts publish looks with a coat or a
sheen under `color`.

`posed` is a showroom of the Pobeda car's surfaces, each coated or sheened
panel beside its twin without the layer: the Baltic blue lacquer (coat
weight 0.5), the enamel (0.5) and the ivory plastic (0.18), each beside its
uncoated twin; the woven cloth with a sheen (weight 1) beside its felt twin;
a surface with both a coat and a sheen, its layer parameters away from
their defaults; the car's glass under a coat; a plain colour; an assembly
lacquered over a part that declares nothing; and a lamp with one switch and
two parts on it, a shade lacquered when the switch is on and matt when off,
and a cushion of velvet when on and felt when off, so switching changes a
coat and a sheen on unmoved bodies and nothing else. `running` and
`clocked` are the same showroom as a running machine, with an instruction
that switches the lamp on, and as a clocked one counting each switching
on.

`receipt.json` records the producer, each document's version, payload and
SHA-256, each model's SHA-256, and the producer's own values: every part's
published `color` by its path of names, and the shade's and the cushion's
looks published numerically with the switch off, on and off. A look's
`coat_weight` and `coat_roughness` are published only at a coat weight
above 0, and its `sheen_weight`, `sheen_roughness` and `sheen_tint` only at
a sheen weight above 0. Fixture documents are never patched by the tests
that read them.
