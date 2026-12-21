# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Framework-level coverage for the inverse of set_keyframe.

`set_keyframe(t)` runs the machine from rest to `t` elapsed seconds, and
`clear_keyframe()` returns the tree to rest. A host that keyframed a node
-- to read a mesh, run a test, or render one instant -- must get the
rest pose back, and whatever it publishes afterwards must be what a tree
never keyframed publishes, not the constants the keyframe computed.

These tests sit at the same layer as test_conrod_symbolic.py: real
fixtures, assembled in-process, with the serialized operations
inspected directly rather than parsed out of `machinome test` output.
"""

from machinome.core.serializer import symbolic_drivers
from machinome.node.assembly import AssemblyNode
from machinome.simulation.enumeration import bind_declared_defaults

from .base import BaseNodeTest
from .meta_project.conrod import Conrod
from .meta_project.nested import Nested
from .meta_project.parts import Cube


def rotations(node):
    return [op for op in node.operations if op.serialized[0] == 'r']


def translations(node):
    return [op for op in node.operations if op.serialized[0] == 't']


def loaded(factory):
    """A fresh node with its declared defaults bound, as the loader
    hands it over."""
    node = factory()
    bind_declared_defaults(node)
    return node


class NonListRenderAssembly(AssemblyNode):
    """An assembly whose render() returns a single node rather than a
    list. `serialize_node` tolerates this deliberately (the partial-node
    representation lifecycle validation handles), so the keyframe
    methods must tolerate it too rather than raising while iterating."""

    def __init__(self):
        self.cube = Cube()
        super().__init__()

    def render(self):
        return self.cube


class ClearKeyframeReturnsToRestTest(BaseNodeTest):

    def test_nested_assemblies_return_to_rest(self):
        node = loaded(Nested)
        node.set_keyframe(0.5)
        self.assertEqual(node.inner.cube.travel.value, 5.0)

        node.clear_keyframe()

        # The motor's part, two assemblies down, stands at rest again.
        self.assertEqual(node.inner.cube.travel.value, 0.0)

    def test_cleared_operations_match_a_never_keyframed_render(self):
        fresh = loaded(Nested)
        expected = [op.serialized for op in fresh.inner.cube.operations]
        self.assertEqual(expected, [['t', ['0.0', '0', '0']]])

        node = loaded(Nested)
        node.set_keyframe(0.5)
        self.assertEqual(
            [op.serialized for op in node.inner.cube.operations],
            [['t', ['5.0', '0', '0']]])

        node.clear_keyframe()

        self.assertEqual(
            [op.serialized for op in node.inner.cube.operations], expected)

    def test_clearing_restores_a_non_linear_symbolic_expression(self):
        fresh = loaded(Conrod)
        with symbolic_drivers(fresh):
            expected = rotations(fresh.rod)[0].serialized[1]
        self.assertEqual(expected, 'asin((0.25 * sin(crank)))')

        node = loaded(Conrod)
        node.set_keyframe(0.1)
        # Keyframed, the swing is the numeric angle a tenth of a turn in.
        self.assertNotIn('crank', rotations(node.rod)[0].serialized[1])
        self.assertNotEqual(rotations(node.rod)[0].serialized[1], '0.0')

        node.clear_keyframe()

        with symbolic_drivers(node):
            self.assertEqual(rotations(node.rod)[0].serialized[1], expected)
        # The static placement applied by render() survives untouched,
        # exactly once, after the joint's own.
        self.assertEqual([op.serialized for op in translations(node.rod)],
                         [op.serialized for op in translations(fresh.rod)])

    def test_a_keyframe_can_be_applied_again_after_clearing(self):
        node = loaded(Conrod)
        node.set_keyframe(0.1)
        keyframed = rotations(node.rod)[0].serialized[1]

        node.clear_keyframe()
        self.assertEqual(rotations(node.rod)[0].serialized[1], '0.0')
        node.set_keyframe(0.1)

        self.assertEqual(rotations(node.rod)[0].serialized[1], keyframed)

    def test_keyframe_cycles_do_not_accumulate_operations(self):
        node = loaded(Conrod)
        placed = len(translations(node.rod))

        for instant in (0.1, 0.25, 0.4):
            node.set_keyframe(instant)
            node.clear_keyframe()

        # One driven rotation and the same translations, no matter how
        # many times the subtree was keyframed and released.
        self.assertEqual(len(rotations(node.rod)), 1)
        self.assertEqual(len(translations(node.rod)), placed)
        self.assertEqual(rotations(node.rod)[0].serialized[1], '0.0')


class PartialNodeKeyframeToleranceTest(BaseNodeTest):
    """Neither keyframe method may raise on an assembly whose render()
    returns something that is not a list or tuple."""

    def test_set_keyframe_tolerates_a_non_list_render(self):
        NonListRenderAssembly().set_keyframe(0.5)

    def test_clear_keyframe_tolerates_a_non_list_render(self):
        NonListRenderAssembly().clear_keyframe()
