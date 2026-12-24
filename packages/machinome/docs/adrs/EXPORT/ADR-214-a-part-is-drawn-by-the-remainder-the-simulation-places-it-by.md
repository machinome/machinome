# ADR-214: A Part Is Drawn by the Remainder the Simulation Places It By

**Status:** Accepted
**Date:** 2026-12-24
**Amends:**
- [ADR-128: A Clocked Root Publishes Its Compiled Machine](../NODE/ADR-128-a-clocked-root-publishes-its-compiled-machine.md)

**Change:** `unify-the-simulation-model`

## Context

The simulation places a part by calling the model's own Python with numbers,
and Python's `%` takes the sign of the divisor. A document's `%` takes the
sign of the dividend. ADR-128 wrote a commit's law with Python's remainder and
left the expressions a part is drawn by as they were, so a part at
`crank % 360` stood at 340 in the simulation and was drawn at −20 with the
crank turned back. No test of a model could say so: tests read the simulation.

Of the 39 models of the one model, seven draw parts by a remainder (the
Curta, the Lumière camera, five presses) and none takes one of a negative.
The Lumière's follower would be drawn 20 mm away, its whole stroke, by a crank
turned 20 degrees back. The pilot chose the simulation's meaning.

## Decision

- **Every expression that poses the tree is written with Python's
  remainder**: a placement, a flexible part's parameters, the turns of a
  figure's bones, a colour's condition, and `places`. It is done once, in
  `bind_document`, which every producer passes through.
- **One function writes it, for a commit's law and for a pose**:
  `floored_remainders` in `machinome.expression_graph`. By a number it writes
  `r + b * (r < 0)`, or `r + b * (r > 0)` below zero, `r` being the document's
  remainder; the longer form is kept for a divisor that is itself an
  expression.
- **What the engine evaluates as a graph is left as written**: a chain, a
  bound and a constraint level. None of it reaches a pose with a remainder in
  it: a rate law refuses one, and a play follows no part a law places.
- **The page asks a control's ratio either way.** `(-crank) % 360` now jumps
  a whole turn where the machine rests, and moves by the published ratio in
  one direction only.

## Alternatives

- *Giving the document's `%` Python's meaning* in both runtimes: every
  document already exported would be drawn by another rule.
- *Writing the remainder where the symbols meet*, in `GraphValue.__mod__`: the
  chains and bounds are built by the same operator and need the other one.

## Consequences

- Of the 39 models' documents 30 keep their bytes and nine are written anew.
  The Gutenberg press's grows the most, by 0.4 KB of 29.3 compressed; the
  1923 Chandler & Price's shrinks by 0.7 KB of 20.1, its events'
  remainders being written short.
- A model exported before keeps what it had until it is exported again.
- A stop still compares by the document's remainder, in the simulation and in
  the page alike: a part at `crank % 360` with a range to 200 stands at 330
  and is not stopped. Open (`workflow/warts.md`).
