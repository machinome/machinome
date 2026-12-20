# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""The Studio skill follows the framework's supported two-color value and
its conditional, `machinome.math.when` (change `choose-by-a-condition`)."""
from pathlib import Path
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
        for phrase in ('not zero', 'document 15', 'API 33',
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
