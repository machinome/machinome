# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`Follow`, refused where it is written."""


class Follow:
    """Refused: a part pushed by two surfaces is stated as what the
    machine remembers."""

    def __init__(self, *arguments, **words):
        raise TypeError(
            'Follow(lower, upper) is not a word of machinome: a part pushed '
            'by two surfaces is stated as what the machine remembers, a '
            'State written by committing relations, and a drives whose law '
            'reads it, as the Curta\'s positioning ball is.')
