# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The manual describes the same mate contract the acceptance fixture runs."""

import unittest
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class MateContractDocumentationTest(unittest.TestCase):
    def test_the_drive_example_executes_and_intersects_its_original_bound(self):
        from machinome.motion.joints import Bound, Revolute
        from machinome.node.assembly import AssemblyNode
        from machinome.node.frames import Frame
        from machinome.simulation import Driver, Sim
        from .test_mate_contracts import Handle, Pawl, move

        text = (ROOT / 'docs/concepts/joints.rst').read_text()
        example = text.partition('For example, with ``Handle``')[2]
        example = example.partition('.. code-block:: python\n\n')[2]
        example = example.partition('\n\n``travel``')[0]
        self.assertTrue(example.startswith('    class Drive(AssemblyNode):'))
        namespace = dict(AssemblyNode=AssemblyNode, Frame=Frame,
                         Bound=Bound, Revolute=Revolute, Handle=Handle, Pawl=Pawl)
        exec(textwrap.dedent(example), namespace)
        Drive = namespace['Drive']
        class Running(Drive):
            request = Driver(default=0)
            relief = Driver(default=0)
            lifting = Driver(default=0)
            request.drives(Drive.travel)
            relief.drives(Drive.pawl.turn)
            lifting.drives(Drive.handle.lift)
        sim = Sim(Running())
        self.assertEqual(move(sim, 'request', to=120).status, 'blocked')
        self.assertEqual(sim.node.handle.travel.value, 90)
        move(sim, 'relief', to=20)
        self.assertEqual(move(sim, 'request', to=120).status, 'blocked')
        self.assertEqual(sim.node.handle.travel.value, 100)

    def test_joints_teaches_mate_read_scope_and_constraint_target(self):
        joints = (ROOT / 'docs/concepts/joints.rst').read_text()
        self.assertIn('reads=(pawl.turn,)', joints)
        self.assertIn('travel.constrain(range=(None, 100))', joints)
        self.assertIn('declaring assembly', joints)
        self.assertNotIn('or reads other coordinates; a mate', joints)

    def test_joints_tells_a_conditional_site_placement(self):
        joints = (ROOT / 'docs/concepts/joints.rst').read_text()
        site = joints.partition(
            'Passed as a **keyword where a parent declares a child**')[2]
        site = ' '.join(site.partition('\nFrames and mates\n')[0].split())
        self.assertIn('finally rests', site)
        self.assertIn('conditional', site)
        self.assertIn('callable of the realized parent', site)

    def test_running_and_reference_admit_explicit_mate_selection(self):
        running = (ROOT / 'docs/concepts/running.rst').read_text()
        reference = (ROOT / 'docs/reference/api.rst').read_text()
        self.assertIn('coordinate=travel', running)
        self.assertIn('generated child joint', reference)
