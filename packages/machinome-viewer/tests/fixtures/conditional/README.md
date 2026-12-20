# Standard-produced conditionals

These two exports were produced by the ordinary
`machinome.core.export.export_node(widget=False)` path from
[`when_project/model.py`](../../../../machinome/tests/when_project/model.py)
by [`when_project/export_fixtures.py`](../../../../machinome/tests/when_project/export_fixtures.py).
The viewer consumes their unchanged JSON and real STL files. Both declare
document version 15: their expressions hold the conditional `(C ? A : B)`
that `machinome.math.when` publishes.

`bench` is the Pobeda car's front bench, an event-driven machine whose two
travel bounds are `when(lift >= 1, -TRAVEL, x)` and `when(lift >= 1,
TRAVEL, x)`: held where it stands while the lever is down, stopped at
either end once it is lifted. `lamp` is a posed dome lamp whose glass's
colour is `when(switch > 0.5, '#ffe684', '#b4b1a4')` and whose marker
turns by a conditional over animation time.

`receipt.json` records the producer, each document's and model's SHA-256,
and the producer's own values: the bench's bank, admitted travel, commits
and stops over the request script of `tests/test_when_engines.py`, from the
framework's `Sim`, and the lamp's two colours. The browser tests drive the
bench through the machine handle's public requests and the lamp through
its ordinary slider, and compare with those values. Fixture documents are
never patched by those tests.
