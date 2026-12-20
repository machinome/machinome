# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""Keep historical fixtures as controls, allowing only the declared v11 gate.

A fixture whose committed document declares the conditional's version or a
later one is not historical: the producer wrote it as it writes today, so
its real document must equal it with nothing rewritten."""
from copy import deepcopy

from machinome.core.serializer import CONDITIONAL_DOCUMENT_VERSION


def without_semantic_upgrade(test, actual, expected):
    result = deepcopy(actual)
    if expected.get('version', 0) >= CONDITIONAL_DOCUMENT_VERSION:
        return result
    if 'program' in expected:
        test.assertEqual(actual['version'], 11)
        test.assertIn(expected['version'], (5, 6, 7, 9, 10))
        test.assertNotEqual(actual['program']['identity'], expected['program']['identity'])
        result['version'] = expected['version']
        result['program']['identity'] = expected['program']['identity']
    return result
