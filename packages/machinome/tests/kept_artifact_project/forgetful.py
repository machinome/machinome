# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A B-rep leaf declaring in `kept_artifacts()` a path it never publishes."""

import build123d as b3d

from machinome.node.build123d import Build123dNode


class ForgetfulPart(Build123dNode):

    def render(self):
        return b3d.Box(4, 3, 2)

    def kept_artifacts(self):
        return (f'{self.basepath}.txt',)
