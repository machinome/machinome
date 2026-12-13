# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Units, grouped by submodule according to what they are.

A project writes ``from machinome import units`` and names a unit in full,
``units.label.Label('digit')``. Each name has one address, the submodule
that defines it: this package loads its submodules and exports no name of
its own. A module whose class body binds the name ``units`` imports the
class from its submodule instead, ``from machinome.units.label import
Label``.

``units.label`` is the one submodule: a unit that is only a label, text
printed beside a number and never used in a calculation.
"""

from machinome.units import label  # noqa: F401

__all__ = []
