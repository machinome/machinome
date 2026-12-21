# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Where `ConvexProfile` and `profile_overlap` were imported from: each is
refused where it is written, with what to write instead."""

from .refusals import ConvexProfile, profile_overlap

__all__ = ['ConvexProfile', 'profile_overlap']
