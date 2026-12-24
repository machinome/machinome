# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A flexible leaf that is a sheet of cloth.

The adapter was written for a sweep and does not ask which of molejo's
objects it holds, so nothing of a sheet's shape is tested here: that is
molejo's. What is, is that a sheet gets through every seam a shape does,
and that a rope passing through the cloth is seen.
"""

import unittest

import molejo
import numpy as np

from machinome.core.serializer import serialize_node, symbolic_document
from machinome.engine.brep import solid_count, solid_volume
from machinome.test import TestCase as GeometryTestCase

from .base import BaseNodeTest


@unittest.skipUnless(hasattr(molejo, 'Sheet'),
                     'the installed molejo has no Sheet: it came with 0.3')
class MolejoSheetTest(BaseNodeTest):

    def rig(self, haul=0.0):
        from .flexible_project import sail

        node = sail.Rig()
        node.set_state(haul=haul)
        node.assemble()
        return node

    def test_the_leaf_travels_as_the_sheets_own_document(self):
        rig = self.rig()
        with symbolic_document(rig):
            leaf, _ = serialize_node(rig, lambda rigid: rigid.name)['children']

        self.assertEqual(leaf['flexible']['tech'], 'molejo')
        self.assertEqual(leaf['flexible']['spec'],
                         rig.sail.render().to_dict())
        self.assertEqual(set(leaf['flexible']['params']),
                         {'foot_x', 'foot_z'})

    def test_the_mesh_is_molejos_evaluation_and_keeps_its_vertices(self):
        for haul in (0.0, 12.0):
            sail = self.rig(haul).sail
            expected = sail.render().evaluate(foot_x=haul / 2,
                                              foot_z=haul - 30.0)
            mesh = sail.base_mesh()
            np.testing.assert_array_equal(np.asarray(mesh.vertices),
                                          expected.vertices)
            np.testing.assert_array_equal(np.asarray(mesh.faces),
                                          expected.faces)

    def test_the_solid_is_one_body_of_the_mesh_volume(self):
        sail = self.rig(8.0).sail
        solid = sail.shape()

        self.assertEqual(solid_count(solid), 1)
        self.assertAlmostEqual(solid_volume(solid) / sail.base_mesh().volume,
                               1.0, delta=0.01)

    def test_cloth_that_reaches_a_rope_is_seen(self):
        asserter = GeometryTestCase()
        clear, struck = self.rig(0.0), self.rig(20.0)

        asserter.assertNotIntersecting(clear.sail, clear.stay)
        asserter.assertIntersecting(struck.sail, struck.stay)
        with self.assertRaises(AssertionError):
            asserter.assertNotIntersecting(struck.sail, struck.stay)
