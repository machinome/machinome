# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A model whose declared app does not exist."""

from machinome.app import App
from tests.machine_project.calculator import Calculator


class Missing(Calculator):
    """Names `App('app/absent.tsx')`, which is not there."""

    app = App('app/absent.tsx')
