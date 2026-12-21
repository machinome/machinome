# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`ConvexProfile` and `profile_overlap`, refused where they are
written."""


_INSTEAD = ('a contact of two profiles is stated as a rule of the '
            'machine\'s position, as the Curta\'s lever is held off its '
            'rest, or as a Bound on the part that meets the other')


class ConvexProfile:
    """Refused: profile contact is not part of machinome."""

    def __init__(self, *arguments, **words):
        raise TypeError(
            f'ConvexProfile(...) is not a word of machinome: {_INSTEAD}.')


def profile_overlap(*arguments, **words):
    """Refused: profile contact is not part of machinome."""
    raise TypeError(
        f'profile_overlap(...) is not a word of machinome: {_INSTEAD}.')
