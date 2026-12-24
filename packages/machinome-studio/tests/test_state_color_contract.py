# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""The Studio skill follows the framework's supported two-color value and
its conditional, `machinome.math.when` (change `choose-by-a-condition`)."""
from pathlib import Path
import re
import unittest


class StateColorContractTest(unittest.TestCase):
    def setUp(self):
        self.text = (Path(__file__).resolve().parents[1] /
                     'machinome/studio/shop-skills/machinome-api/SKILL.md').read_text()

    def test_helper_matches_the_shared_source_contract(self):
        for phrase in ('from machinome.math import when',
                       'when(condition, something, otherwise)',
                       'same body', 'document 14', 'API 30',
                       'reset', 'restore', 'replay', 'emitted light'):
            self.assertIn(phrase, self.text)

    def test_the_conditional_and_its_limits(self):
        for phrase in ('not zero', 'document 15', 'API 34',
                       '(C ? A : B)', 'Python computes both',
                       'starting state', 'refused when the machine is built',
                       'which parts exist'):
            self.assertIn(phrase, self.text)

    def test_color_when_is_named_only_as_deprecated(self):
        self.assertNotIn('import color_when', self.text)
        for line in self.text.splitlines():
            if 'color_when' in line:
                with self.subTest(line=line):
                    self.assertIn('deprecated', line.lower())

    def test_a_part_s_material_and_surface(self):
        # `make-a-part-of-a-material`: the skill teaches the framework's
        # materials and the format and viewer that read a look.
        for phrase in ('from machinome.material import', 'Material(',
                       'SurfaceMaterial(', 'Color(', 'transmission_weight',
                       'document 16', 'API 35', 'plain see-through'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.text)

    def test_a_coat_a_sheen_and_a_blender_part_s_surface(self):
        # `read-a-blend-parts-surface`: the skill teaches a surface's coat
        # and sheen, the format and viewer that read them, and the surface
        # a Blender part shows from its file.
        for phrase in ('coat_weight', 'coat_roughness', 'sheen_weight',
                       'sheen_roughness', 'sheen_tint', 'document 17',
                       'API 36', 'shows the material its object has',
                       'takes the file\'s place', 'logger `node.blender`'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.text)

    def test_a_figure_bent_by_a_blender_file_s_bones(self):
        # `pose-a-figure-by-its-bones`: the skill teaches the two names,
        # what the file must hold, and the format and viewer that carry it.
        text = ' '.join(self.text.split())
        for phrase in ('import BlenderNode, Bone, FigureNode',
                       '`Bone(name)`', '`rotate(angle, axis)`',
                       'no part of the machine', 'Armature modifier last',
                       'document 18', 'API 38'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_a_colour_string_and_the_old_path_are_named_only_as_deprecated(self):
        # A marking's `color='#FFFFFF'` keyword stays a string; a node's
        # `color = '#…'` and `when` over two strings are deprecated, and so
        # is `machinome.production.material`.
        string_colour = re.compile(r'''color = ['"]#|when\([^)]*['"]#[0-9a-fA-F]{6}['"]''')
        lines = self.text.splitlines()
        found = 0
        for number, line in enumerate(lines):
            if string_colour.search(line) or 'machinome.production.material' in line:
                found += 1
                near = ' '.join(lines[max(0, number - 2):number + 3]).lower()
                with self.subTest(line=line):
                    self.assertIn('deprecated', near)
        self.assertGreater(found, 0, 'the skill names no deprecated spelling')
