# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Framework-level regression for issue #19: a FRESH node.assemble() in
the document's symbolic walk (exactly what the viewer/build path's
publication takes) on a genuinely non-linear kinematic must complete,
not raise, and must serialize the operation as the expected
asin(...)-containing expression over the crank input.

Uses tests/meta_project/conrod.py (a real fixture, exercised
end-to-end via `machinome test` by tests/test_meta.py's
NonLinearSymbolicMathMetaTest) directly, instantiated and assembled
in-process the way tests/test_two_pipes.py exercises flat_project
fixtures -- this is the layer BELOW the meta harness: it inspects the
serialized operation directly rather than parsing `machinome test`
subprocess output."""

from machinome.core.serializer import symbolic_drivers
from machinome.simulation.enumeration import bind_declared_defaults

from .base import BaseNodeTest
from .meta_project.conrod import Conrod


class ConrodSymbolicAssemblyTest(BaseNodeTest):

    def test_fresh_assemble_does_not_raise_on_a_symbolic_input(self):
        # Pre-fix: math.asin(...) of a symbolic value raised
        # `TypeError: must be real number, not OpenSCADConstant`
        # here, during the render -> node.assemble().
        node = Conrod()
        bind_declared_defaults(node)

        with symbolic_drivers(node):
            node.assemble()

    def test_serializes_the_expected_asin_expression(self):
        node = Conrod()
        bind_declared_defaults(node)

        with symbolic_drivers(node):
            rotations = [
                op for op in node.rod.operations
                if op.serialized[0] == 'r'
            ]
            self.assertEqual(len(rotations), 1)
            angle_expr = rotations[0].serialized[1]

        self.assertIn('asin(', angle_expr)
        self.assertIn('crank', angle_expr)
        self.assertEqual(angle_expr, 'asin((0.25 * sin(crank)))')
