# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A figure stands in the scene and is no part of the machine (OpenSpec
change `pose-a-figure-by-its-bones`, capability `figures`): no piece, no
owner owed, skipped by the checks over a whole machine, and measured posed
where a test names it, whatever was asked of it before. The body is made by
hand; no test here needs Blender.
"""

import os
import warnings

import cadquery as cq
import trimesh

from machinome.material import Color
from machinome.motion.ports import RotationalPort
from machinome.node.assembly import AssemblyNode
from machinome.node.cadquery import CadQueryNode
from machinome.node.declarative import StructureError
from machinome.node.fusion import FusionNode
from machinome.production.item import Item
from machinome.production.mass import SolidMass
from machinome.production.process import Printed
from machinome.production.profile import Production
from machinome.test import TestCase as MachineTestCase

from .blend_project import figures
from .figure_support import ReadByHand
from .test_blender_node import BuildDirTestCase
from .test_blender_node import setUpModule  # noqa: F401 - the placeholder


class Bar(CadQueryNode):
    """A bar beside the column, where a raised hand reaches it."""

    def render(self):
        return cq.Workplane('XY').box(10, 10, 10)


class Post(CadQueryNode):
    def render(self):
        return cq.Workplane('XY').box(12, 12, 12)


class Split(CadQueryNode):
    """One part in two pieces."""

    def render(self):
        return cq.Workplane('XY').box(2, 2, 2).union(
            cq.Workplane('XY').box(2, 2, 2).translate((8, 0, 0)))


class Bowing(figures.ByHand):
    def simulate(self):
        self.upper.rotate(self._bow, (0, 1, 0))

    _bow = 90


class Machine(AssemblyNode):
    """Two parts clear of each other, and a figure whose raised hand passes
    through the bar while its shirt overlaps its body."""

    bar = Bar()
    post = Post()
    worker = Bowing()

    def render(self):
        self.bar.translate((100, 0, 0))
        self.post.translate((-100, 0, 0))


class Clashing(Machine):
    def render(self):
        self.bar.translate((100, 0, 0))
        self.post.translate((106, 0, 0))


class Broken(Machine):
    piece = Split()


class SceneTestCase(ReadByHand, BuildDirTestCase):

    def machine(self, Class=Machine):
        self.read_by_hand()
        machine = self.built(Class())
        machine.assemble()
        return machine

    def checking(self, node):
        case = MachineTestCase()
        case.set_node(node)
        return case


class NoPartOfTheMachineTest(SceneTestCase):

    def test_a_figure_is_named_placed_and_coloured_as_an_assembly(self):
        class Two(AssemblyNode):
            first = figures.ByHand()
            second = figures.ByHand()

            def render(self):
                self.first.color = Color('#112233')
                self.second.color = Color('#445566')
                self.second.translate((300, 0, 0))

        machine = self.machine(Two)

        self.assertEqual([child.name for child in machine.children],
                         ['first', 'second'])
        self.assertEqual([part.name for part in machine.second.children],
                         ['trunk', 'sleeve'])
        self.assertAlmostEqual(
            machine.second.trunk.mesh.bounds[0][0]
            - machine.first.trunk.mesh.bounds[0][0], 300, places=4)

    def test_no_check_over_the_machine_sees_the_figure(self):
        machine = self.machine()
        case = self.checking(machine)
        self.assertFalse(trimesh.boolean.intersection(
            [machine.bar.mesh, machine.worker.hand.mesh],
            engine='manifold').is_empty)

        case.assertNoSolidInterference(machine)
        case.assertNoDisconnectedSolids(machine)
        with self.assertWarns(DeprecationWarning):
            case.assertNoPairwiseIntersections(machine)

    def test_each_check_still_fails_for_the_machine_itself(self):
        clashing = self.machine(Clashing)
        case = self.checking(clashing)
        with self.assertRaisesRegex(AssertionError, 'bar'):
            case.assertNoSolidInterference(clashing)
        with self.assertWarns(DeprecationWarning), \
                self.assertRaisesRegex(AssertionError, 'bar'):
            case.assertNoPairwiseIntersections(clashing)
        broken = self.machine(Broken)
        with self.assertRaisesRegex(AssertionError, 'piece'):
            self.checking(broken).assertNoDisconnectedSolids(broken)

    def test_a_check_given_a_figure_alone_finds_nothing(self):
        machine = self.machine()

        with self.assertWarns(DeprecationWarning):
            self.checking(machine).assertNoPairwiseIntersections(
                machine.worker)

    def test_a_fusion_takes_no_figure(self):
        class Fused(FusionNode):
            bar = Bar()
            worker = figures.ByHand()

        self.read_by_hand()
        with self.assertRaisesRegex(Exception, 'non-rigid child worker'):
            Fused().build_stls()


class MachineProduction(Production[Machine]):
    bar = Item(Machine.bar, Printed(), mass=SolidMass())
    post = Item(Machine.post, Printed(), mass=SolidMass())


class ProductionTest(SceneTestCase):

    def test_a_profile_that_owns_the_rigid_parts_is_complete(self):
        profile = MachineProduction(self.machine())

        self.assertEqual(
            {line.occurrence_paths: line.status for line in profile.bom},
            {('bar',): 'assigned', ('post',): 'assigned'})
        exported = profile.export(os.path.join(self.directory.name, 'made'))
        self.assertTrue(exported.coverage_complete)


class MeasuredPosedTest(SceneTestCase):

    def test_a_named_part_is_measured_as_it_stands(self):
        machine = self.machine()
        case = self.checking(machine)

        case.assertIntersecting(machine.bar, machine.worker.sleeve)
        machine.worker._bow = 0
        machine.render()
        with self.assertRaises(AssertionError):
            case.assertIntersecting(machine.bar, machine.worker.sleeve)
        case.assertNotIntersecting(machine.bar, machine.worker.sleeve)

    def test_a_rigid_mesh_left_at_its_name_is_not_measured(self):
        """The same class built rigid before left an STL at the part's own
        name, whole in the way of the bar."""
        machine = self.machine()
        sleeve = machine.worker.sleeve
        trimesh.creation.box((400, 400, 400)).export(sleeve.stl_file)
        machine.worker._bow = 0
        machine.render()
        case = self.checking(machine)

        case.assertNotIntersecting(machine.bar, sleeve)
        os.remove(sleeve.stl_file)
        case.assertNotIntersecting(machine.bar, sleeve)


class Hatted(figures.ByHand):
    """The garment placed by the figure's own render()."""

    def render(self):
        self.sleeve.translate((0, 0, 500))


class Bare(figures.ByHand):
    def render(self):
        self.sleeve.omit()


class PlacedByAPort(figures.ByHand):
    """A render() that reads a port, which runs again at every binding."""

    lift = RotationalPort()

    def render(self):
        self.sleeve.translate((0, 0, 500 + (self.lift.value or 0)))


class ReadFirstTest(SceneTestCase):
    """A figure's part is one from the figure's construction: what is asked
    of it first, before anything renders the figure, is answered as it is
    later. Each reading is made with nothing at the part's rigid name and
    with a mesh a rigid part of the class left there."""

    #: The garment as it stands at rest.
    REST = [[-12, -12, 55], [12, 12, 110]]

    def setUp(self):
        super().setUp()
        self.read_by_hand()

    def first(self, asked, Class=figures.ByHand):
        """`asked(figure)` of a figure nothing has been asked of, beside a
        build's artifacts: twice, the second time with the rigid mesh at the
        garment's name."""
        self.built(Class())
        for left in (False, True):
            with self.subTest(rigid_mesh_left=left):
                figure = Class()
                if left:
                    trimesh.creation.box((400, 400, 400)).export(
                        figure.sleeve.stl_file)
                asked(figure)

    def assertBounds(self, mesh, expected):
        for found, bound in zip(mesh.bounds, expected):
            for a, b in zip(found, bound):
                self.assertAlmostEqual(a, b, places=4)

    def test_its_mesh(self):
        self.first(lambda figure:
                   self.assertBounds(figure.sleeve.mesh, self.REST))

    def test_it_is_not_rigid(self):
        def asked(figure):
            self.assertFalse(figure.sleeve.rigid)
            with self.assertRaisesRegex(Exception, 'is not rigid'):
                figure.sleeve.stl

        self.first(asked)

    def test_what_a_picture_takes(self):
        def asked(figure):
            sleeve = figure.sleeve
            sleeve.present(sleeve)
            pictured = [name for name in os.listdir(sleeve.build_dir)
                        if name.endswith('.stl')
                        and name != os.path.basename(sleeve.stl_file)]
            self.assertEqual(len(pictured), 1, pictured)
            self.assertBounds(trimesh.load(
                os.path.join(sleeve.build_dir, pictured[0])), self.REST)

        self.first(asked)

    def test_an_assertion_that_takes_a_node(self):
        away, across = self.built(Bar()), self.built(Bar())
        away.translate((100, 0, 85))
        across.translate((0, 0, 85))
        case = MachineTestCase()
        self.first(lambda figure:
                   case.assertNotIntersecting(away, figure.sleeve))
        self.first(lambda figure:
                   case.assertIntersecting(across, figure.sleeve))

    def test_its_build(self):
        """A part prepared by itself keeps the file its figure bends."""
        part = figures.ByHand().sleeve
        part.build_stls()

        self.assertFalse(os.path.exists(part.stl_file))
        self.assertBounds(part.mesh, self.REST)

    def test_where_the_figure_places_it(self):
        there = [[-12, -12, 555], [12, 12, 610]]
        self.first(lambda figure:
                   self.assertBounds(figure.sleeve.mesh, there), Hatted)
        away = self.built(Bar())
        away.translate((0, 0, 85))
        self.first(lambda figure: MachineTestCase().assertNotIntersecting(
            away, figure.sleeve), Hatted)

    def test_a_part_the_figure_leaves_out(self):
        """Its file is there when another figure's build made it."""
        self.built(figures.ByHand())
        self.first(lambda figure:
                   self.assertBounds(figure.sleeve.mesh, self.REST), Bare)

    def test_from_the_render_of_the_machine_that_holds_it(self):
        read = []

        class Holding(AssemblyNode):
            bar = Bar()
            worker = figures.ByHand()

            def render(self):
                read.append(self.worker.sleeve.mesh)
                self.bar.translate((0, 0, read[-1].bounds[1][2]))

        self.built(figures.ByHand())
        Holding().render()

        self.assertBounds(read[0], self.REST)

    def test_from_the_figures_own_render(self):
        """A part is measured there as far as it is placed; the piece of a
        bone, which is of all the parts, is not there yet."""
        read = []

        class Measuring(figures.ByHand):
            def render(self):
                self.sleeve.translate((0, 0, 500))
                read.append(self.sleeve.mesh)

        class Asking(figures.ByHand):
            def render(self):
                self.sleeve.translate((0, 0, self.hand.mesh.bounds[1][2]))

        self.built(figures.ByHand())
        Measuring().render()
        self.assertBounds(read[0], [[-12, -12, 555], [12, 12, 610]])
        with self.assertRaisesRegex(
                StructureError, r"Asking: the mesh of the bone 'hand' was "
                r"asked in the figure's own render\(\)"):
            Asking().render()

    def test_a_reading_places_nothing(self):
        """However many are made, in a figure whose render() runs again at
        every binding too."""
        self.built(figures.ByHand())
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', FutureWarning)
            for first in ('hand', 'sleeve'):
                figure = PlacedByAPort()
                if first == 'hand':
                    figure.render()
                with self.subTest(first=first):
                    for _ in range(3):
                        getattr(figure, first).mesh
                        self.assertBounds(figure.sleeve.mesh,
                                          [[-12, -12, 555], [12, 12, 610]])

    def test_a_figure_is_refused_when_read_and_not_when_constructed(self):
        class WithABar(figures.ByHand):
            bar = Bar()

        self.built(figures.ByHand())
        figure = WithABar()

        self.assertTrue(figure.bar.rigid)
        with self.assertRaisesRegex(TypeError, "holds 'bar'"):
            figure.sleeve.mesh

    def test_the_class_outside_a_figure_is_rigid(self):
        figure = figures.ByHand()
        alone = self.built(figures.Sleeve())

        self.assertTrue(alone.rigid)
        self.assertEqual(alone.stl, alone.stl_file)
        self.assertFalse(figure.sleeve.rigid)
        self.assertTrue(figures.Sleeve.rigid)
