# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Several pairs compared at once by `assertNoSolidInterference` (OpenSpec
`compare-several-pairs-at-once`): the same pairs share a place, every one is
named, a repeated or a kept pair is not compared again, and no process
outlives the run."""

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
from contextlib import contextmanager
from unittest import TestCase, skipUnless
from unittest.mock import patch

import cadquery as cq
from trimesh.creation import box

import machinome.test as test_module
from machinome import _pair_workers as workers
from machinome.brep_artifacts import write_brep
from machinome.brep_cache import cached_shape
from machinome.node.operations import Translation

from .test_assembly_integrity import Assembly, RigidNode
from .test_verdict_store import StoreTestCase, forget_process_state
from .test_verdict_store_cli import run, write_fixture


asserter = test_module.TestCase()


def probe(source):
    return subprocess.run(
        [sys.executable, '-c', textwrap.dedent(source)],
        capture_output=True, text=True, timeout=120)

PAIR = re.compile(r'(\w+) should not interfere with (\w+) '
                  r'\(intersection volume ([-+.\deinf]+)\)')


class BrepPart(RigidNode):

    brep = True

    def __init__(self, name, stl_file, brep_file):
        super().__init__(name, stl_file)
        self.brep_file = brep_file

    def shape(self):
        return cached_shape(self.brep_file)


class ShapeOnlyPart(BrepPart):
    """A part whose shape was composed here and has no file of its own."""

    def shape(self):
        return self.composed


class JobsTestCase(StoreTestCase):

    def setUp(self):
        super().setUp()
        self.addCleanup(workers.close)
        self.jobs(2)

    def jobs(self, jobs, engine='brep'):
        test_module.set_comparison_policy(test_module.ComparisonPolicy(
            engine, jobs=jobs, volume_epsilon=0.0))

    def cube(self, name, size, x, kind=BrepPart):
        """A cube `size` wide, its low corner at `x`: cubes of one size are
        one file."""
        file = f'cube-{size}'
        stl, brep = (self.artifact_path(file, one) for one in ('stl', 'brep'))
        if not os.path.exists(stl):
            mesh = box((size,) * 3)
            mesh.apply_translation([size / 2] * 3)
            mesh.export(stl)
            write_brep(self.solid(size), brep, 1 * 10 ** 9)
        part = kind(name, stl, brep)
        part.operations.append(Translation([x, 0, 0], part))
        return part

    def solid(self, size):
        return cq.Workplane('XY').box(size, size, size,
                                      centered=False).val().wrapped

    def row(self):
        """Three overlaps, 1, 8 and 27 mm³, and two parts clear of it all."""
        return Assembly('row', [
            self.cube('a', 4, 0), self.cube('b', 1, 3.0),
            self.cube('c', 5, 20), self.cube('d', 2, 23),
            self.cube('e', 6, 40), self.cube('f', 3, 43),
            self.cube('g', 7, 60), self.cube('h', 7, 80)])

    def failure(self, assembly):
        with self.assertRaises(AssertionError) as caught:
            asserter.assertNoSolidInterference(assembly)
        return str(caught.exception)

    def found(self, assembly):
        return [(one, two, round(float(volume), 6)) for one, two, volume
                in PAIR.findall(self.failure(assembly))]

    @contextmanager
    def asked(self):
        """The questions handed to the processes, in order."""
        seen = []

        def answers(questions, jobs):
            questions = list(questions)
            seen.extend(questions)
            return original(questions, jobs)

        original = workers.answers
        with patch.object(workers, 'answers', answers):
            yield seen


class EveryPairTest(JobsTestCase):

    def test_every_pair_that_shares_a_place_is_named_the_largest_first(self):
        for engine in ('brep', 'mesh'):
            with self.subTest(engine=engine):
                forget_process_state()
                self.jobs(2, engine)
                self.assertEqual(self.found(self.row()), [
                    ('e', 'f', 27.0), ('c', 'd', 8.0), ('a', 'b', 1.0)])
                self.assertTrue(self.failure(self.row()).startswith(
                    '3 pairs of solids share a place:\n'))

    def test_without_jobs_the_first_is_named_and_no_process_starts(self):
        self.jobs(None)
        with patch.object(workers, 'answers',
                          side_effect=AssertionError('a process')):
            self.assertEqual(self.found(self.row()), [('a', 'b', 1.0)])

    def test_one_job_names_every_pair_and_starts_no_process(self):
        self.jobs(1)
        with patch.object(workers, 'answers',
                          side_effect=AssertionError('a process')):
            self.assertEqual(len(self.found(self.row())), 3)

    def test_one_overlap_is_said_as_it_is_without_jobs(self):
        def assembly():
            return Assembly('pair', [
                self.cube('a', 4, 0), self.cube('b', 1, 3.5),
                self.cube('c', 5, 20), self.cube('d', 2, 25)])

        together = self.failure(assembly())
        self.jobs(None)
        forget_process_state()
        self.assertEqual(together, self.failure(assembly()))
        self.assertNotIn('\n', together)

    def test_parts_that_only_touch_pass(self):
        asserter.assertNoSolidInterference(Assembly('touching', [
            self.cube('a', 4, 0), self.cube('b', 1, 4),
            self.cube('c', 5, 5), self.cube('d', 2, 10)]))

    def test_the_run_s_volume_epsilon_is_applied_to_the_answers(self):
        test_module.set_comparison_policy(test_module.ComparisonPolicy(
            'mesh', 8.5, jobs=2))
        self.assertEqual(self.found(self.row()), [('e', 'f', 27.0)])


class AskedOnceTest(JobsTestCase):

    def test_a_repeated_pair_is_asked_once_and_named_each_time(self):
        with self.asked() as questions:
            found = self.found(Assembly('bolts', [
                part for i in range(4) for part in (
                    self.cube(f'plate{i}', 4, 20 * i),
                    self.cube(f'bolt{i}', 1, 20 * i + 3.5))
            ] + [self.cube('c', 5, 90), self.cube('d', 2, 93)]))
        self.assertEqual(len(questions), 2)
        self.assertEqual(sorted(found), [('c', 'd', 8.0)] + [
            (f'plate{i}', f'bolt{i}', 0.5) for i in range(4)])

    def test_the_largest_files_are_asked_first(self):
        fine = cq.Workplane('XY').box(3, 3, 3, centered=False) \
            .faces('>Z').workplane().rarray(.5, .5, 4, 4).hole(.2)
        self.cube('f', 3, 43)
        write_brep(fine.val().wrapped, self.artifact_path('cube-3', 'brep'),
                   1 * 10 ** 9)
        with self.asked() as questions:
            self.failure(self.row())
        self.assertEqual(len(questions), 3)
        self.assertTrue(
            any(side.file.endswith('cube-3.brep') for side in
                (questions[0].first, questions[0].second)), questions)

    def test_a_kept_verdict_is_served_with_jobs_and_without(self):
        first = self.failure(self.row())
        for jobs in (2, None):
            self.fresh_process()
            self.jobs(jobs)
            with self.asked() as questions, patch.object(
                    test_module, '_compared_shapes',
                    side_effect=AssertionError('compared again')):
                again = self.failure(self.row())
            self.assertEqual(questions, [])
            if jobs:
                self.assertEqual(again, first)

    def test_what_the_face_boxes_settle_is_not_asked_and_is_kept(self):
        ring = cq.Workplane('XY').box(10, 10, 10).rect(6, 6) \
            .cutThruAll().val().wrapped
        stl, brep = (self.artifact_path('ring', one)
                     for one in ('stl', 'brep'))
        box((10, 10, 10)).export(stl)
        write_brep(ring, brep, 1 * 10 ** 9)
        assembly = Assembly('bearing', [
            BrepPart('ring', stl, brep), self.cube('ball', 2, -1),
            self.cube('far', 4, 30), self.cube('near', 1, 33.5)])
        with self.asked() as questions:
            self.assertEqual(self.found(assembly), [('far', 'near', 0.5)])
        self.assertEqual(questions, [])
        self.fresh_process()
        with patch.object(test_module, '_faces_disjoint',
                          side_effect=AssertionError('settled again')):
            self.failure(assembly)


class HeldHereTest(JobsTestCase):

    def test_a_part_with_no_file_is_compared_by_the_run_itself(self):
        composed = self.cube('f', 3, 43, ShapeOnlyPart)
        composed.composed = self.solid(3)
        row = self.row()
        row.children = tuple(composed if one.name == 'f' else one
                             for one in row.children)
        composed._parent = row
        with self.asked() as questions:
            self.assertEqual(self.found(row), [
                ('e', 'f', 27.0), ('c', 'd', 8.0), ('a', 'b', 1.0)])
        self.assertEqual(len(questions), 2)

    def test_a_file_changed_since_it_was_read_is_not_compared_for_it(self):
        for engine, extension in (('brep', 'brep'), ('mesh', 'stl')):
            with self.subTest(engine=engine):
                forget_process_state()
                self.jobs(2, engine)
                row = self.row()
                path = self.artifact_path('cube-3', extension)
                with open(path, 'rb') as handle:
                    before = handle.read()
                original = workers.answers

                def rewritten(questions, jobs):
                    if extension == 'brep':
                        write_brep(self.solid(2.5), path, 1 * 10 ** 9)
                        return original(questions, jobs)
                    # The mesh the run holds was decoded from these bytes.
                    for one in row.children:
                        test_module._cached_mesh_solid(one.stl_file)
                    box((1, 1, 1)).export(path)
                    return original(questions, jobs)

                with patch.object(workers, 'answers', rewritten):
                    found = self.found(row)
                self.assertEqual(found, [
                    ('e', 'f', 27.0), ('c', 'd', 8.0), ('a', 'b', 1.0)])
                with open(path, 'wb') as handle:
                    handle.write(before)


class ProcessesTest(JobsTestCase):

    def alive(self):
        return [one for one in workers._idle if one.process.is_alive()]

    def started(self):
        """The processes a first check leaves waiting for the next."""
        asserter.assertNoSolidInterference(Assembly('clear', [
            self.cube('a', 4, 0), self.cube('b', 1, 4),
            self.cube('c', 5, 5), self.cube('d', 2, 10)]))
        self.assertEqual(len(self.alive()), 2)
        return [one.process for one in workers._idle]

    def held(self, then):
        """The processes stopped where they stand, so that none answers,
        and `then` done once the questions are out."""
        processes = self.started()
        for one in processes:
            os.kill(one.pid, signal.SIGSTOP)
        self.addCleanup(lambda: [one.kill() for one in processes])
        timer = threading.Timer(0.5, then, [processes])
        timer.start()
        self.addCleanup(timer.join)
        return processes

    def test_the_processes_are_used_again(self):
        first = {one.pid for one in self.started()}
        self.failure(self.row())
        self.assertEqual({one.process.pid for one in workers._idle}, first)

    def test_a_process_that_ends_is_an_error_by_its_pair(self):
        self.held(lambda processes: processes[0].kill())
        with self.assertRaisesRegex(
                RuntimeError, r'comparing (a and b|c and d|e and f) ended '
                              r'.*fewer jobs'):
            asserter.assertNoSolidInterference(self.row())

    def test_an_interrupted_run_leaves_no_process(self):
        processes = self.held(
            lambda _: os.kill(os.getpid(), signal.SIGINT))
        with self.assertRaises(KeyboardInterrupt):
            asserter.assertNoSolidInterference(self.row())
        workers.close()
        self.assertEqual([one.is_alive() for one in processes],
                         [False, False])

    @skipUnless(sys.platform == 'linux', 'the system ends it on Linux only')
    def test_a_run_that_is_killed_leaves_no_process(self):
        killed = probe('''
            import os, signal
            import numpy as np
            from machinome import _pair_workers as workers

            side = workers.Side('gone', '/nowhere/gone.stl', None, np.eye(4))
            question = workers.Question('mesh', side, side, 'two parts')
            assert [one for _, one in workers.answers([question], 2)] == [None]
            process = workers._idle[0].process.pid
            os.kill(process, signal.SIGSTOP)  # as deaf as one in a boolean
            print(process, flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
        ''')
        process = int(killed.stdout)
        for _ in range(100):
            if not os.path.exists(f'/proc/{process}'):
                return
            time.sleep(0.1)
        os.kill(process, signal.SIGKILL)
        self.fail('the process outlived the run')

    def test_a_process_lost_while_it_waited_is_replaced(self):
        processes = self.started()
        processes[0].kill()
        processes[0].join()
        self.assertEqual(len(self.found(self.row())), 3)

    def test_a_pair_that_cannot_be_compared_hides_no_other(self):
        open_box = box((3, 3, 3))
        open_box.apply_translation([1.5] * 3)
        open_box.update_faces([True] * 11 + [False])
        self.cube('f', 3, 43)
        open_box.export(self.artifact_path('cube-3', 'stl'))

        def raised(assembly, jobs):
            self.jobs(jobs, 'mesh')
            with self.assertRaises(Exception) as caught:
                asserter.assertNoSolidInterference(assembly)
            return type(caught.exception), str(caught.exception)

        # The bad mesh alone, beside a pair that only touches: the very
        # error of a run without jobs.
        clear = [self.cube('m', 4, 80), self.cube('n', 1, 84)]
        kind, words = raised(
            Assembly('bad', self.row().children[4:6] + tuple(clear)), None)
        self.assertIs(kind, ValueError)
        self.assertEqual((kind, words), raised(Assembly(
            'bad', self.row().children[4:6] + tuple(clear)), 2))

        # Beside pairs that share a place, it comes after them.
        for jobs in (1, 2):
            with self.subTest(jobs=jobs):
                kind, message = raised(self.row(), jobs)
                self.assertIs(kind, AssertionError)
                self.assertEqual(
                    [pair[:2] for pair in PAIR.findall(message)],
                    [('c', 'd'), ('a', 'b')])
                self.assertEqual(
                    message.splitlines()[-1],
                    f'e and f could not be compared: {words}')

        # Two of them and nothing else: an error naming both.
        kind, message = raised(Assembly('two', [
            self.cube('p', 6, 0), self.cube('q', 3, 3),
            self.cube('r', 7, 40), self.cube('s', 3, 42)]), 2)
        self.assertIs(kind, RuntimeError)
        self.assertIn('p and q could not be compared', message)
        self.assertIn('r and s could not be compared', message)


OVERLAPS = '''

from machinome.node.assembly import AssemblyNode as _Assembly


class Crowded(_Assembly):
    """The pin raised into a block without its bore, twice, and the plate
    pushed into a third."""

    first = Block()
    second = Block()
    pin = Pin()
    plate = Plate()

    def render(self):
        self.second.translate([7, 0, 0])
        self.pin.translate([5, 0, 0])
        self.plate.translate([0, 0, 5])
'''

CROWDED_TEST = '''
from machinome.test import TestCase

from .crowded import Crowded


class CrowdedTest(TestCase):
    node = Crowded

    def test_a_first_pair_is_compared_in_the_run_itself(self):
        self.assertIntersecting(self.node.first, self.node.second)

    def test_no_solid_interference(self):
        self.assertNoSolidInterference(self.node)
'''


class CommandTest(TestCase):

    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.mkdtemp(prefix='machinome-jobs-')
        cls.project = os.path.join(cls.scratch, 'project')
        write_fixture(cls.project)
        package = os.path.join(cls.project, 'vfixture')
        with open(os.path.join(package, 'crowded.py'), 'w') as handle:
            handle.write('from .machine import Block, Pin, Plate\n' + OVERLAPS)
        with open(os.path.join(package, 'test_crowded.py'), 'w') as handle:
            handle.write(CROWDED_TEST)
        cls.crowded = os.path.join('vfixture', 'crowded.py') + ':Crowded'
        cls.alone = run(cls.project, cls.crowded, store='off')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.scratch, ignore_errors=True)

    def test_jobs_name_every_pair_after_the_run_has_used_the_kernel(self):
        one_by_one = run(self.project, self.crowded, '--jobs', '1',
                         store='off')
        together = run(self.project, self.crowded, '--jobs', '3',
                       store='off')

        self.assertEqual(self.alone.results, together.results,
                         together.stdout + together.stderr)
        self.assertEqual(together.results['test_no_solid_interference'],
                         'failed')
        self.assertEqual(together.returncode, 1)
        pairs = PAIR.findall(together.stdout)
        self.assertGreater(len(pairs), 1, together.stdout)
        self.assertEqual(pairs, PAIR.findall(one_by_one.stdout))
        self.assertEqual(len(PAIR.findall(self.alone.stdout)), 1)
        self.assertIn(PAIR.findall(self.alone.stdout)[0], pairs)

    def test_a_passing_run_prints_what_it_prints_without_jobs(self):
        alone = run(self.project, store='off')
        together = run(self.project, '--jobs', '2', store='off')

        self.assertEqual(together.results, alone.results)
        self.assertEqual(
            sorted(together.stdout_without_times.splitlines()),
            sorted(alone.stdout_without_times.splitlines()))

    def test_a_number_that_is_none_is_refused_before_anything_is_built(self):
        shutil.rmtree(os.path.join(self.project, '_build'),
                      ignore_errors=True)
        for number, said in (('0', '--jobs'), ('-2', '--jobs'),
                             ('many', '--jobs')):
            with self.subTest(number=number):
                refused = run(self.project, '--jobs', number)
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn(said, refused.stderr)
                self.assertFalse(os.path.exists(
                    os.path.join(self.project, '_build')))
