# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A plain class, not a node, declaring an app: a node class that inherits
it has `app/index.tsx` beside this file, which need not exist."""

from machinome.app import App


class AppMixin:
    """Declares `App('app/index.tsx')` for the node classes that mix it in."""

    app = App('app/index.tsx')
