# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Models whose export may hold the parts of one layer (OpenSpec change
`export-one-layer`).

The originating project is `projects/engines-reconstruction`: its car's
braking layer is to be exported alone, as an exhibit. Nothing here is the
car. `car.py:Car` is a small machine with a `State` whose braking parts sit at the
bottom of chains of groups that each hold one group, so that every rule of
the cut has a case; `AppCar` is the same machine declaring an app;
`running.py:Rig` is a running machine with controls, for the controls a
one-layer export must carry; `untagged.py` and `conflict.py` are the two
models the export refuses.
"""
