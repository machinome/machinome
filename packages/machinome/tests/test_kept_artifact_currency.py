# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A B-rep leaf's kept artifacts join its currency (OpenSpec change
`bend-a-sheet`, design Decision 5; capability `leaf-contract`, "What the
core guarantees a leaf").

A B-rep leaf that publishes one more artifact in `materialize` and declares
it in `kept_artifacts()` is prepared again, and a build does not take its
published model as current, while that artifact is not current; a leaf
that keeps nothing, and a mesh leaf whose kept `.scad` is missing, are
skipped exactly as before.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from unittest import TestCase

import build123d as b3d
from solid2 import cube
from trimesh.creation import box

from machinome.core.builder import Builder
from machinome.node.build123d import Build123dNode
from machinome.node.solid2 import Solid2Node

KEPT_TEXT = 'a kept artifact\n'


class KeepingPart(Build123dNode):
    """A B-rep leaf keeping one artifact beyond its STL and BREP, written
    through the declared members only."""

    def render(self):
        return b3d.Box(4, 3, 2)

    @property
    def kept_file(self):
        return f'{self.basepath}.txt'

    def materialize(self, rendered):
        super().materialize(rendered)

        def write(temporary):
            with open(temporary, 'w') as handle:
                handle.write(KEPT_TEXT)

        self.publish_artifact(self.kept_file, write)

    def kept_artifacts(self):
        return (self.kept_file,)


class PlainPart(Build123dNode):
    """A B-rep leaf keeping nothing."""

    def render(self):
        return b3d.Box(4, 3, 2)


class ScadPart(Solid2Node):
    """A mesh leaf, whose kept `.scad` does not decide its preparation."""

    def render(self):
        return cube(2)


def observed(path):
    status = os.stat(path)
    return status.st_ino, status.st_mtime_ns, status.st_size


class KeptArtifactCurrencyTest(TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        previous = os.environ.get('SOLID_BUILD_DIR')
        os.environ['SOLID_BUILD_DIR'] = self.directory.name
        self.addCleanup(self.restore, previous)

    @staticmethod
    def restore(previous):
        if previous is None:
            os.environ.pop('SOLID_BUILD_DIR', None)
        else:
            os.environ['SOLID_BUILD_DIR'] = previous

    def built_keeping_part_without_its_kept_file(self):
        first = KeepingPart()
        first.assemble()
        self.assertTrue(os.path.isfile(first.kept_file))
        os.remove(first.kept_file)
        second = KeepingPart()
        self.assertTrue(second._up_to_date(second.stl_file))
        self.assertTrue(second._up_to_date(second.brep_file))
        return second

    def test_a_lost_kept_artifact_makes_a_brep_leaf_unskippable(self):
        part = self.built_keeping_part_without_its_kept_file()

        self.assertFalse(part._prepare_can_be_skipped())

    def test_a_lost_kept_artifact_alone_is_written_again(self):
        part = self.built_keeping_part_without_its_kept_file()
        stl, brep = observed(part.stl_file), observed(part.brep_file)

        part.assemble()

        with open(part.kept_file) as handle:
            self.assertEqual(handle.read(), KEPT_TEXT)
        self.assertTrue(part._up_to_date(part.kept_file))
        self.assertEqual(observed(part.stl_file), stl)
        self.assertEqual(observed(part.brep_file), brep)

    def test_a_build_is_not_current_while_a_kept_artifact_is_lost(self):
        part = self.built_keeping_part_without_its_kept_file()
        builder = Builder('model.py', build_dir=self.directory.name,
                          watch=False)
        builder.node = part

        self.assertFalse(builder._artifacts_are_current())

    def test_a_current_kept_artifact_leaves_the_leaf_skippable(self):
        KeepingPart().assemble()
        part = KeepingPart()
        builder = Builder('model.py', build_dir=self.directory.name,
                          watch=False)
        builder.node = part

        self.assertTrue(part._prepare_can_be_skipped())
        self.assertTrue(builder._artifacts_are_current())

    def test_a_brep_leaf_keeping_nothing_is_skipped_as_before(self):
        PlainPart().assemble()
        part = PlainPart()

        self.assertEqual(part.kept_artifacts(), ())
        self.assertTrue(part._prepare_can_be_skipped())

    def test_a_kept_artifact_materialize_leaves_stale_is_refused(self):
        from tests.kept_artifact_project.forgetful import ForgetfulPart
        part = ForgetfulPart()

        with self.assertRaises(RuntimeError) as raised:
            part.assemble()

        message = str(raised.exception)
        for words in (part.name, 'ForgetfulPart',
                      f'{part.basepath}.txt', 'kept_artifacts()',
                      'a kept artifact is published in materialize through '
                      'publish_artifact'):
            with self.subTest(words=words):
                self.assertIn(words, message)

    def test_the_build_of_such_a_leaf_ends_refused(self):
        project = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               'kept_artifact_project')
        copy = os.path.join(self.directory.name, 'project')
        shutil.copytree(project, copy,
                        ignore=shutil.ignore_patterns('_build',
                                                      '__pycache__'))
        environment = {key: value for key, value in os.environ.items()
                       if key != 'SOLID_BUILD_DIR'}
        try:
            result = subprocess.run(
                [sys.executable, '-c',
                 'from machinome.cli import manage; manage()', 'build'],
                cwd=copy, capture_output=True, text=True, env=environment,
                timeout=60)
        except subprocess.TimeoutExpired:
            self.fail('the build of a leaf whose kept artifact its '
                      'materialize leaves stale did not end within 60 s')

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('a kept artifact is published in materialize through '
                      'publish_artifact', result.stdout + result.stderr)

    def test_a_mesh_leaf_s_missing_kept_scad_does_not_decide(self):
        part = ScadPart()

        def write(temporary):
            box(extents=(2, 2, 2)).export(temporary, file_type='stl')

        part.publish_artifact(part.stl_file, write)
        self.assertEqual(part.kept_artifacts(), (part.scad_file,))
        self.assertFalse(os.path.exists(part.scad_file))

        self.assertTrue(part._prepare_can_be_skipped())
