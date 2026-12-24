# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Filesystem-level proofs for direct, per-artifact publication."""

import os
import shutil
import tempfile
import threading
from subprocess import CalledProcessError
from unittest import TestCase

from machinome.core.builder import atomic_write, prepare_build_dir


class AtomicArtifactPublicationTest(TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='machinome-publication-')
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.artifact = os.path.join(self.root, '_build', 'part.stl')
        os.makedirs(os.path.dirname(self.artifact))

    def test_polling_reader_never_observes_a_partial_artifact(self):
        atomic_write(self.artifact, b'old-artifact')
        observed = []
        stop = threading.Event()

        def reader():
            while not stop.is_set():
                with open(self.artifact, 'rb') as artifact:
                    observed.append(artifact.read())

        watcher = threading.Thread(target=reader)
        watcher.start()
        try:
            for _ in range(100):
                atomic_write(self.artifact, b'new-artifact' * 1000)
                atomic_write(self.artifact, b'old-artifact')
        finally:
            stop.set()
            watcher.join()

        self.assertTrue(observed)
        self.assertTrue(all(value in (b'old-artifact',
                                      b'new-artifact' * 1000)
                            for value in observed))

    def test_open_reader_finishes_old_artifact_after_replacement(self):
        atomic_write(self.artifact, b'old-artifact')
        with open(self.artifact, 'rb') as reader:
            atomic_write(self.artifact, b'new-artifact')
            self.assertEqual(reader.read(), b'old-artifact')
        with open(self.artifact, 'rb') as reader:
            self.assertEqual(reader.read(), b'new-artifact')


class PreviousPublicationMigrationTest(TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='machinome-migration-')
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.build_dir = os.path.join(self.root, '_build')
        self.previous = os.path.join(self.root, '_build.previous')
        self.stale = os.path.join(self.root, '_build.stale')
        self.notes = os.path.join(self.root, '_build.notes')
        self.lock = os.path.join(self.root, '_build.lock')
        os.makedirs(self.previous)
        os.makedirs(self.stale)
        with open(os.path.join(self.previous, 'viewer.json'), 'w') as output:
            output.write('{}')
        with open(os.path.join(self.stale, 'keep.txt'), 'w') as output:
            output.write('unowned sibling')
        with open(self.notes, 'w') as output:
            output.write('user notes')
        with open(self.lock, 'w') as output:
            output.write('held elsewhere')
        os.symlink(os.path.basename(self.previous), self.build_dir)

    def test_symlink_publication_is_converted_once_in_place(self):
        prepare_build_dir(self.build_dir)

        self.assertTrue(os.path.isdir(self.build_dir))
        self.assertFalse(os.path.islink(self.build_dir))
        self.assertTrue(os.path.isfile(os.path.join(self.build_dir,
                                                    'viewer.json')))
        self.assertFalse(os.path.exists(self.previous))
        self.assertTrue(os.path.isfile(os.path.join(self.stale, 'keep.txt')))
        self.assertTrue(os.path.isfile(self.notes))
        self.assertTrue(os.path.isfile(self.lock))


class BuildDirectoryPreparationOwnershipTest(TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='machinome-preparation-')
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.build_dir = os.path.join(self.root, '_build')
        os.makedirs(self.build_dir)

    def test_ordinary_preparation_preserves_every_sibling(self):
        notes = os.path.join(self.root, '_build.notes')
        backup = os.path.join(self.root, '_build.backup')
        legacy_looking = os.path.join(self.root, '_build.a1b2c3d4')
        with open(notes, 'w') as output:
            output.write('user notes')
        os.makedirs(backup)
        with open(os.path.join(backup, 'keep.txt'), 'w') as output:
            output.write('user backup')
        os.makedirs(legacy_looking)
        with open(os.path.join(legacy_looking, 'viewer.json'), 'w') as output:
            output.write('user-controlled data')

        prepare_build_dir(self.build_dir)

        self.assertTrue(os.path.isfile(notes))
        self.assertTrue(os.path.isfile(os.path.join(backup, 'keep.txt')))
        self.assertTrue(os.path.isfile(os.path.join(
            legacy_looking, 'viewer.json')))


class RenderVisibilityTest(TestCase):
    """A render must not make the previous artifact disappear.

    Rendering used to delete the artifact and point OpenSCAD at its final
    path, so for the whole render — seconds on a real part — a consumer saw
    no file at all, then a growing one. The render now writes a temporary
    sibling that `finish()` moves into place.
    """

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='machinome-render-')
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def test_render_leaves_the_previous_artifact_in_place(self):
        from unittest.mock import Mock, patch
        from machinome.node.base import StlRenderStart
        from machinome.node.openscad.leaf import ScadLeafNode

        node = Mock(spec=ScadLeafNode)
        node.stl_file = os.path.join(self.root, 'part.stl')
        node.scad_file = os.path.join(self.root, 'part.scad')
        node.lock_file = os.path.join(self.root, 'part.stl.lock')
        node.mtime = 0
        node.mtime_ns = 0
        # Stubbed for the same reason mtime_ns is: both are read straight
        # out of the node and written to the filesystem, and a Mock's
        # stand-in for either is not something a file can hold. None is
        # the honest value here -- nothing vouches for this artifact.
        node.source_digest = None
        node.rigid = True
        node._up_to_date = lambda path: False
        node._stl_generation_locked = False
        node.stl_builder_command_for = \
            ScadLeafNode.stl_builder_command_for.__get__(node)
        with open(node.stl_file, 'w') as previous:
            previous.write('previous complete artifact')

        with patch('machinome.node.openscad.leaf.Popen',
                   return_value=Mock(pid=4321)) as popen:
            with self.assertRaises(StlRenderStart) as raised:
                ScadLeafNode.generate_stl(node)

        with open(node.stl_file) as artifact:
            self.assertEqual(artifact.read(), 'previous complete artifact',
                             'the render removed the artifact readers hold')
        output = popen.call_args[0][0][popen.call_args[0][0].index('-o') + 1]
        self.assertNotEqual(output, node.stl_file,
                            'OpenSCAD wrote straight to the published path')
        self.assertEqual(output, raised.exception.temporary_file)
        self.assertTrue(output.endswith('.tmp'))

        with open(output, 'w') as rendered:
            rendered.write('new artifact')
        raised.exception.finish()

        with open(node.stl_file) as artifact:
            self.assertEqual(artifact.read(), 'new artifact')
        self.assertFalse(os.path.exists(output))

    def test_failed_render_discards_private_files_and_preserves_artifact(self):
        from unittest.mock import Mock
        from machinome.node.base import StlRenderStart

        target = os.path.join(self.root, 'part.stl')
        temporary = os.path.join(self.root, '.part.stl.failed.tmp')
        lock = os.path.join(self.root, 'part.stl.lock')
        with open(target, 'w') as artifact:
            artifact.write('previous complete artifact')
        with open(temporary, 'w') as artifact:
            artifact.write('failed renderer output')
        with open(lock, 'w') as handle:
            handle.write('4321')

        proc = Mock(args=['openscad', 'part.scad'], pid=4321)
        proc.wait.return_value = 1
        job = StlRenderStart(proc, target, temporary, 0, lock)

        with self.assertRaises(CalledProcessError) as raised:
            job.wait()

        self.assertEqual(raised.exception.returncode, 1)
        with open(target) as artifact:
            self.assertEqual(artifact.read(), 'previous complete artifact')
        self.assertFalse(os.path.exists(temporary))
        self.assertFalse(os.path.exists(lock))


class RunningSnapshotWarningTest(TestCase):
    """(7.4) The build publishes a document and warns once when the
    installed viewer does not list its version."""

    def setUp(self):
        from tests.base import BUILD_DIR
        from machinome.simulation.enumeration import bind_declared_defaults
        from tests.machine_project.counter import Counter

        if os.path.exists(BUILD_DIR):
            shutil.rmtree(BUILD_DIR)
        os.makedirs(BUILD_DIR)
        self.addCleanup(shutil.rmtree, BUILD_DIR, ignore_errors=True)
        self.build_dir = BUILD_DIR
        self.node = Counter()
        bind_declared_defaults(self.node)
        self.node.assemble()
        self.node.build_stls()

    def published(self, message):
        import json
        from unittest.mock import patch
        from machinome.core import builder as builder_module
        from machinome.core.builder import Builder

        builder = Builder('model.py', build_dir=self.build_dir, watch=False)
        builder.node = self.node
        with patch.object(builder_module.viewers,
                          'unreadable', return_value=message):
            if message is None:
                builder._write_viewer_snapshot()
                records = []
            else:
                with self.assertLogs('core.builder', level='WARNING') as log:
                    builder._write_viewer_snapshot()
                records = log.output
        with open(os.path.join(self.build_dir, 'viewer.json')) as handle:
            return json.load(handle), records

    def test_the_document_is_published_and_the_warning_is_one(self):
        document, records = self.published(
            'document version 18; the installed viewer renders 1, 2, 3, 4 '
            '(machinome-viewer 0.1.0)')
        self.assertEqual(document['version'], 18)
        self.assertIn('machine', document)
        warnings = [line for line in records if 'document version 18' in line]
        self.assertEqual(len(warnings), 1, records)

    def test_a_viewer_that_can_read_it_is_not_warned_about(self):
        document, records = self.published(None)
        self.assertEqual(document['version'], 18)


class SweepByDeclarationTest(TestCase):
    """(`openscad-out`, 2.8) The sweep keeps an artifact because a node of
    the published tree declares it in `kept_artifacts()`, never by its
    suffix; an artifact published as transient goes on every successful
    build, changed document or not, and a build publishing an unchanged
    document removes nothing else."""

    def setUp(self):
        from unittest.mock import patch
        self.build_dir = tempfile.mkdtemp(prefix='sweep-by-declaration-')
        self.addCleanup(shutil.rmtree, self.build_dir, ignore_errors=True)
        environment = patch.dict(os.environ,
                                 {'SOLID_BUILD_DIR': self.build_dir})
        environment.start()
        self.addCleanup(environment.stop)

    def built(self):
        from machinome.simulation.enumeration import bind_declared_defaults
        from tests.scad_where_read_project.machine import Machine
        node = Machine()
        bind_declared_defaults(node)
        node.build_stls()
        fine = next(child for child in node.children
                    if type(child).__name__ == 'FineCylinder')
        return node, fine

    def publish(self, node):
        from machinome.core.builder import Builder
        builder = Builder('model.py', build_dir=self.build_dir, watch=False)
        builder.node = node
        builder._write_viewer_snapshot()

    def change_the_published_document(self):
        with open(os.path.join(self.build_dir, 'viewer.json'), 'wb') as one:
            one.write(b'{}')

    def test_a_family_leaf_keeps_its_scad_through_a_changed_document(self):
        from machinome import currency
        node, fine = self.built()
        self.publish(node)
        before = os.stat(fine.scad_file)
        self.change_the_published_document()
        node, fine = self.built()
        self.publish(node)
        self.assertTrue(os.path.exists(fine.scad_file))
        self.assertTrue(os.path.exists(currency.sidecar(fine.scad_file)))
        after = os.stat(fine.scad_file)
        self.assertEqual((after.st_ino, after.st_mtime_ns),
                         (before.st_ino, before.st_mtime_ns))

    def test_the_scad_is_kept_by_declaration_not_by_suffix(self):
        from unittest.mock import patch
        from machinome import currency
        from machinome.node.solid2 import Solid2Node
        node, fine = self.built()
        self.publish(node)
        self.change_the_published_document()
        node, fine = self.built()
        with patch.object(Solid2Node, 'kept_artifacts', lambda self: (),
                          create=True):
            self.publish(node)
        self.assertFalse(os.path.exists(fine.scad_file))
        self.assertFalse(os.path.exists(currency.sidecar(fine.scad_file)))

    def test_a_transient_artifact_goes_on_an_unchanged_document(self):
        from machinome import currency
        node, fine = self.built()
        self.publish(node)
        digest, fingerprint = node.source_digest, node.source_fingerprint
        transient = os.path.join(self.build_dir, 'left-behind.txt')
        kept_stl = os.path.join(self.build_dir, 'other-parameters.stl')
        kept_text = os.path.join(self.build_dir, 'other-parameters.s'
                                 'cad')
        for path in (transient, kept_stl, kept_text):
            with open(path, 'w') as handle:
                handle.write('written for one use\n')
        currency.record(transient, digest, fingerprint, transient=True)
        currency.record(kept_stl, digest, fingerprint)
        currency.record(kept_text, digest, fingerprint)
        with open(os.path.join(self.build_dir, 'viewer.json'), 'rb') as one:
            document = one.read()

        self.publish(node)

        with open(os.path.join(self.build_dir, 'viewer.json'), 'rb') as two:
            self.assertEqual(two.read(), document)
        self.assertFalse(os.path.exists(transient))
        self.assertFalse(os.path.exists(currency.sidecar(transient)))
        for path in (kept_stl, kept_text):
            with self.subTest(path=os.path.basename(path)):
                self.assertTrue(os.path.exists(path))
                self.assertTrue(os.path.exists(currency.sidecar(path)))
        self.assertTrue(os.path.exists(fine.scad_file))

    def test_the_viewer_marks_only_a_root_it_does_not_keep_transient(self):
        from machinome import currency
        from machinome.node.openscad.writer import scad_file
        from machinome.viewer import viewer
        from tests.scad_where_read_project.machine import (FineCylinder,
                                                           Machine)
        from machinome.simulation.enumeration import bind_declared_defaults
        openscad = viewer('openscad')
        root = Machine()
        bind_declared_defaults(root)
        openscad.present(root, self.build_dir)
        self.assertTrue(os.path.exists(scad_file(root)))
        self.assertIs(currency.recorded_transient(scad_file(root)), True)

        own = FineCylinder()
        openscad.present(own, self.build_dir)
        self.assertTrue(os.path.exists(own.scad_file))
        self.assertIs(currency.recorded_transient(own.scad_file), False)

    def test_the_builder_names_no_kind_of_artifact_it_sweeps(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / 'machinome' / 'core'
                  / 'builder.py').read_text()
        self.assertNotIn('s' 'cad_only', source)
        self.assertNotIn('.s' 'cad', source)
