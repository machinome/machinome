# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A project whose parts are objects of Blender files.

Shaped like a real project: wrapper modules declare the parts, one class
per part, and an assembly holds two of them. The `.blend` files are not
committed: `tests/blend_fixtures.py`, run by Blender, writes them here once
per test session, and `tests/test_blender_node.py` writes the placeholder
its tests without Blender need (OpenSpec change `wrap-a-blend-part`,
design.md Decision 10).
"""
