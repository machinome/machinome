# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A handed part: one master authored for the right-hand side, mirrored
across Y in code for the left. `left` is a build parameter, so the two
sides are two artifacts of one class."""

from machinome.node.blender import BlenderNode
from machinome.parameters import Flag

from .parts import MIRROR_Y


class HandedSkin(BlenderNode):
    """The right-hand master as authored, or its mirror image."""

    left = Flag(False)

    def adjust(self, mesh):
        if not self.left:
            return mesh
        return mesh.copy().apply_transform(MIRROR_Y)


class Skin(HandedSkin):
    blend_source = 'single.blend'
