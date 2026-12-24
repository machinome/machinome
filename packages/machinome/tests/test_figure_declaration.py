# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Declaring a figure and its bones (OpenSpec change
`pose-a-figure-by-its-bones`, capability `figures`): the two names, a bone
under any attribute and the class statements refused, the turns refused
outside the figure's own `simulate()`, the children a figure takes, and
constructing without Blender. No test here needs Blender.
"""

import json
import os
import subprocess
import sys
import tempfile
import textwrap
from unittest import TestCase

import cadquery as cq

from machinome.node.assembly import AssemblyNode
from machinome.node.base import AbstractBaseNode
from machinome.node.blender import BlenderNode, Bone, FigureNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.fusion import FusionNode
from machinome.node.leaf import LeafNode
from machinome.node.markings import Flat, Marking, Svg
from machinome.node.supported import NODE_TYPES

from .blend_project import figures
from .blender_support import PROJECT
from .figure_support import ReadByHand
from .test_blender_node import BuildDirTestCase
from .test_blender_node import setUpModule  # noqa: F401 - the placeholder


class NamesTest(TestCase):

    def test_the_two_names_are_the_blender_node_types(self):
        self.assertEqual(NODE_TYPES['blender'].classes,
                         ('BlenderNode', 'FigureNode', 'Bone'))
        self.assertEqual(FigureNode.__module__, 'machinome.node.blender')
        self.assertEqual(Bone.__module__, 'machinome.node.blender')
        self.assertTrue(issubclass(FigureNode, AssemblyNode))

    def test_the_node_root_sends_a_reader_to_the_blender_module(self):
        import machinome.node
        for name in ('FigureNode', 'Bone'):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ImportError,
                                            'machinome.node.blender'):
                    getattr(machinome.node, name)

    def test_no_public_name_is_added_to_any_node(self):
        """A figure's class says no public name an assembly's does not, and
        the node base says none it did not."""
        public = {name for name in dir(FigureNode) if name[0] != '_'}
        self.assertEqual(public, {name for name in dir(AssemblyNode)
                                  if name[0] != '_'})
        for cls in (AbstractBaseNode, LeafNode, BlenderNode):
            with self.subTest(cls=cls.__name__):
                self.assertEqual(
                    [name for name in dir(cls) if name[0] != '_'
                     and any(word in name.lower() for word in
                             ('bone', 'skin', 'figure', 'pose'))], [])

    def test_no_public_name_is_added_to_a_figure_or_its_part(self):
        """What the framework keeps on an instance begins with an
        underscore; `rigid` is a part's own answer, not a new name."""
        machine = figures.ByHand()
        plain = figures.Trunk()
        assembly = PlainAssembly()
        assembly.render()
        machine._link_children([machine.trunk, machine.sleeve])

        added = {name for name in vars(machine.trunk) if name[0] != '_'}
        self.assertEqual(added - set(vars(plain)), {'rigid'})
        self.assertEqual(
            {name for name in vars(machine) if name[0] != '_'}
            - {name for name in vars(assembly) if name[0] != '_'},
            {'trunk', 'sleeve'})


class PlainAssembly(AssemblyNode):
    pass


class BoneDeclarationTest(TestCase):

    def test_a_bone_is_found_under_any_attribute(self):
        class Pessoa(FigureNode):
            corpo = figures.Trunk()
            braco = Bone('upper_arm.L')

        one, other = Pessoa(), Pessoa()

        self.assertIsInstance(Pessoa.braco, Bone)
        self.assertIs(one.braco, one.braco)
        self.assertIsNot(one.braco, other.braco)
        self.assertEqual(one.braco.operations, [])
        self.assertIn('upper_arm.L', repr(one.braco))

    def test_a_subclass_inherits_and_replaces_a_bone(self):
        class Base(FigureNode):
            arm = Bone('arm.L')
            leg = Bone('leg.L')

        class Right(Base):
            arm = Bone('arm.R')

        class Legless(Base):
            leg = None

        self.assertIn('arm.R', repr(Right().arm))
        self.assertIn('leg.L', repr(Right().leg))
        self.assertIn('arm.L', repr(Base().arm))
        self.assertIsNone(Legless().leg)
        self.assertEqual(Legless._declared_bones, {'arm': 'arm.L'})
        self.assertEqual(Right._declared_bones,
                         {'arm': 'arm.R', 'leg': 'leg.L'})

    def test_a_plain_mixin_gives_its_bones(self):
        class Hands:
            hand = Bone('hand.L')

        class Worker(Hands, FigureNode):
            arm = Bone('arm.L')

        self.assertIn('hand.L', repr(Worker().hand))
        self.assertEqual(Worker._declared_bones,
                         {'arm': 'arm.L', 'hand': 'hand.L'})

    def refused(self, declare):
        with self.assertRaises(TypeError) as raised:
            declare()
        self.assertIs(type(raised.exception), TypeError)
        return str(raised.exception)

    def test_a_bone_outside_a_figure_is_refused(self):
        def assembly():
            class Machine(AssemblyNode):
                arm = Bone('arm.L')

        def leaf():
            class Body(BlenderNode):
                blend_source = 'figure.blend'
                elbow = Bone('arm.L')

        def mixed():
            class Hands:
                hand = Bone('hand.L')

            class Machine(Hands, AssemblyNode):
                pass

        for declare, named in ((assembly, 'Machine.arm'),
                               (leaf, 'Body.elbow'), (mixed, 'hand')):
            with self.subTest(named=named):
                message = self.refused(declare)
                self.assertIn(named, message)
                self.assertIn('a Bone belongs in a FigureNode', message)
        self.assertIn('Machine', self.refused(mixed))

    def test_a_bone_assigned_outside_a_class_body_is_refused(self):
        class Worker(FigureNode):
            arm = Bone('arm.L')

        Worker.leg = Bone('leg.L')

        def inherit():
            class Tall(Worker):
                pass

        for refuse in (inherit, lambda: Worker().leg):
            message = self.refused(refuse)
            self.assertIn('leg', message)
            self.assertIn('Worker', message)
            self.assertIn('outside a class body', message)

    def test_one_bone_under_two_attributes_is_refused(self):
        def declare():
            class Worker(FigureNode):
                arm = Bone('arm.L')
                left = Bone('arm.L')

        def inherit():
            class Base(FigureNode):
                arm = Bone('arm.L')

            class Worker(Base):
                left = Bone('arm.L')

        for refuse in (declare, inherit):
            message = self.refused(refuse)
            for word in ('Worker', "'arm.L'", 'arm', 'left'):
                self.assertIn(word, message)

    def test_a_name_that_is_not_a_name_is_refused(self):
        for value in ('', None, 3, b'arm.L'):
            def declare():
                class Worker(FigureNode):
                    arm = Bone(value)

            with self.subTest(value=value):
                message = self.refused(declare)
                self.assertIn('Worker.arm', message)
                self.assertIn(repr(value), message)


class TurnedInRender(FigureNode):
    trunk = figures.Trunk()
    upper = Bone('upper')

    def render(self):
        self.upper.rotate(10, (1, 0, 0))


class Outsider(AssemblyNode):
    worker = figures.ByHand()

    def simulate(self):
        self.worker.upper.rotate(10, (1, 0, 0))


class Pair(AssemblyNode):
    """A figure that turns the other's bone."""

    first = figures.ByHand()
    second = figures.ByHand()


class TurnTest(BuildDirTestCase):

    def refused(self, call):
        with self.assertRaises(RuntimeError) as raised:
            call()
        message = str(raised.exception)
        self.assertIn('port', message)
        self.assertIn("'upper'", message)
        return message

    def test_a_turn_in_the_figures_own_simulate(self):
        figure = figures.ByHand()
        figure._turns = (('upper', 10, (1, 0, 0)), ('upper', 20, (0, 0, 1)))

        figure.render()
        figure.render()

        self.assertEqual([operation.serialized
                          for operation in figure.upper.operations],
                         [['r', '10', (1, 0, 0)], ['r', '20', (0, 0, 1)]])

    def test_a_turn_returns_the_bone(self):
        class Chained(FigureNode):
            trunk = figures.Trunk()
            upper = Bone('upper')

            def simulate(self):
                self.returned = self.upper.rotate(10, (1, 0, 0))

        figure = Chained()
        figure.render()

        self.assertIs(figure.returned, figure.upper)

    def test_a_turn_in_render_is_refused(self):
        message = self.refused(TurnedInRender().render)

        self.assertIn('TurnedInRender', message)
        self.assertIn('render()', message)

    def test_a_turn_from_the_machine_is_refused(self):
        message = self.refused(Outsider().render)

        for word in ('worker', 'ByHand', 'Outsider'):
            self.assertIn(word, message)

    def test_a_turn_outside_a_simulation_is_refused(self):
        figure = figures.ByHand()
        figure.render()

        message = self.refused(lambda: figure.upper.rotate(10, (1, 0, 0)))

        self.assertIn('ByHand', message)
        self.assertEqual(figure.upper.operations, [])


class Box(CadQueryNode):
    def render(self):
        return cq.Workplane('XY').box(1, 1, 1)


class Fused(FusionNode):
    one = Box()


class Marked(figures.Trunk):
    blend_source = 'blend_project/placeholder.blend'
    badge = Marking(Svg('layer_export_project/label.svg'),
                    Flat(at=(0, 0, 0), normal=(0, 0, 1), x_axis=(1, 0, 0)),
                    color='#ffffff')


class Adjusted(figures.Trunk):
    blend_source = 'blend_project/placeholder.blend'

    def adjust(self, mesh):
        return mesh


class ChildrenTest(ReadByHand, BuildDirTestCase):

    def refusal(self, Figure):
        self.read_by_hand()
        figure = Figure()
        with self.assertRaises(TypeError) as raised:
            figure.build_stls()
        self.assertEqual(self.runs, [])
        self.assertEqual(
            [name for _, _, files in os.walk(self.directory.name)
             for name in files if name.endswith(('.skin', '.stl'))], [])
        return str(raised.exception)

    def test_a_child_of_another_kind_is_refused(self):
        for made in (Box, PlainAssembly, Fused, figures.ByHand):
            class Mixed(FigureNode):
                trunk = figures.Trunk()
                hat = made()

            with self.subTest(made=made.__name__):
                message = self.refusal(Mixed)
                self.assertIn('Mixed', message)
                self.assertIn('hat', message)
                self.assertIn('BlenderNode parts only', message)

    def test_a_marked_part_is_refused(self):
        class Badged(FigureNode):
            trunk = Marked()

        message = self.refusal(Badged)

        for word in ('Badged', 'trunk', 'badge'):
            self.assertIn(word, message)

    def test_an_adjusted_part_is_refused(self):
        class Corrected(FigureNode):
            trunk = Adjusted()

        message = self.refusal(Corrected)

        for word in ('Corrected', 'trunk', 'adjust'):
            self.assertIn(word, message)

    def test_two_files_are_refused(self):
        other = os.path.join(PROJECT, 'other_placeholder.blend')
        with open(other, 'wb') as stream:
            stream.write(b'not a Blender file either\n')
        self.addCleanup(os.remove, other)
        Elsewhere = type('Elsewhere', (BlenderNode,), {
            '__module__': figures.__name__,
            'blend_source': 'other_placeholder.blend'})

        class Two(FigureNode):
            trunk = figures.Trunk()
            hat = Elsewhere()

        message = self.refusal(Two)

        for word in ('Two', 'trunk', 'hat', 'placeholder.blend',
                     'other_placeholder.blend'):
            self.assertIn(word, message)

    def test_the_class_elsewhere_is_the_rigid_part_it_was(self):
        figure = figures.ByHand()
        figure.render()

        self.assertFalse(figure.trunk.rigid)
        self.assertFalse(figure.trunk.flexible)
        self.assertTrue(figures.Trunk().rigid)
        self.assertTrue(figures.Trunk.rigid)


#: A project holding a figure, constructed in a child process whose PATH
#: holds no `blender` and which refuses every process.
CONSTRUCT_WITHOUT_BLENDER = '''
import json, os, shutil, subprocess, sys
def refuse(*args, **kwargs):
    raise AssertionError('a process was started')
subprocess.Popen = refuse
subprocess.run = refuse
os.system = refuse
sys.path.insert(0, os.getcwd())
import model
node = model.Machine()
node.set_state(lift=30)
print(json.dumps([shutil.which('blender'), node.worker.name,
                  [op.serialized for op in node.worker.arm.operations]]))
'''


class WithoutBlenderTest(BuildDirTestCase):

    def test_a_model_with_a_figure_constructs_and_moves(self):
        with tempfile.TemporaryDirectory() as project:
            for name, content in (
                    ('pyproject.toml',
                     "[project]\nname = 'shop'\nversion = '1'\n"
                     "[tool.machinome]\nmodel = 'model:Machine'\n"),
                    ('body.blend', 'not a Blender file\n'),
                    ('model.py', textwrap.dedent('''
                        from machinome.motion.ports import RotationalPort
                        from machinome.node.assembly import AssemblyNode
                        from machinome.node.blender import (BlenderNode,
                                                            Bone, FigureNode)
                        from machinome.simulation import Driver

                        class Body(BlenderNode):
                            blend_source = 'body.blend'

                        class Worker(FigureNode):
                            lift = RotationalPort()
                            body = Body()
                            arm = Bone('arm.L')

                            def simulate(self):
                                self.arm.rotate(self.lift.value, (0, 1, 0))

                        class Machine(AssemblyNode):
                            lift = Driver(default=0.0, range=(0.0, 90.0))
                            worker = Worker()

                            def simulate(self):
                                self.connect(self.lift, self.worker.lift)
                        '''))):
                with open(os.path.join(project, name), 'w') as stream:
                    stream.write(content)
            environment = dict(os.environ, PATH=project)
            environment.pop('SOLID_BUILD_DIR', None)
            completed = subprocess.run(
                [sys.executable, '-c', CONSTRUCT_WITHOUT_BLENDER],
                cwd=project, env=environment, capture_output=True, text=True,
                timeout=120)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout.splitlines()[-1]),
                         [None, 'worker', [['r', '30', [0, 1, 0]]]])

