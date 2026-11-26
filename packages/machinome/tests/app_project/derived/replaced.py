# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A subclass in another directory that replaces its base's app by
assigning a new `App` to the name the base's is under: its app is
`panel/index.tsx` beside this file, which need not exist."""

from machinome.app import App
from tests.app_project.calculator_app import CalculatorApp


class ReplacedApp(CalculatorApp):
    """`CalculatorApp` with an app of its own, `App('panel/index.tsx')`."""

    app = App('panel/index.tsx')
