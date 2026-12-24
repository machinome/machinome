# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

import argparse
import os
import sys
import bdb
import time
import traceback
import unittest
from termcolor import colored
from machinome.core.loader import (
    ProjectManifestError, load_tests, load_node, read_project, resolve_node,
    select_model,
    import_module_from_path, find_class,
    AmbiguousNodeError, project_root, _defined_classes,
)
from machinome.core.builder import project_build_lock
from machinome import _pair_workers, brep_cache
from machinome.engine import MeshEngineUnavailable, require_mesh_engine
from machinome.node.base import AbstractBaseNode
from machinome.test import (ComparisonPolicy, DEFAULT_PLACEMENT_QUANTUM,
                             resolve_comparison_policy, set_comparison_policy)
from machinome._verdict_store import flush as flush_verdict_store


class StopTestRun(Exception):
    """Internal control-flow signal raised to unwind out of the test run
    when --failfast is set and a test fails the run."""


def _instant_text(instant):
    """An instant as a failure report names it: written so that handing
    it back to `@testing_instant` reproduces the very value the runner
    gave `set_keyframe` -- an integer as written, any other number in the
    shortest form that reads back as the same float."""
    if isinstance(instant, int) and not isinstance(instant, bool):
        return str(instant)
    try:
        return repr(float(instant))
    except (TypeError, ValueError):
        return str(instant)


def _reset_placement_cache_for_run():
    """Clear B-rep placement retention for a new run.

    A fresh CLI process has no placement cache. This only matters when a
    managed run is established in an interpreter that already used B-rep
    geometry. The memo module imports no B-rep engine, so clearing it
    costs a mesh-only run nothing.
    """
    brep_cache._reset_placement_cache()


class Test:
    """Nodes may implement tests by inheriting machinome.test.TestCaseMixin
    and creating test methods starting with test_.
    Run all tests from a node."""

    needs_node = True

    def __init__(self):
        self.num_tests = 0
        self.num_passed = 0
        self.num_failed = 0
        self.num_errors = 0
        self.num_skipped = 0
        self.num_expected_failures = 0
        self.num_unexpected_successes = 0
        self.failfast = False

    def add_arguments(self, parser):
        parser.add_argument('--failfast',
                            action='store_true',
                            help='Stop the test run on the first error.')
        engine = parser.add_mutually_exclusive_group()
        engine.add_argument(
            '--brep', dest='engine', action='store_const', const='brep',
            help='Compare B-rep parts on the B-rep engine (the default, and '
                 'what SOLID_TEST_ENGINE=brep selects).')
        engine.add_argument(
            '--mesh', dest='engine', action='store_const', const='mesh',
            help='Compare every pair on the parts\' meshes, at tessellation '
                 'precision: the fast development loop, selected for a '
                 'checkout by SOLID_TEST_ENGINE=mesh in its .env.')
        parser.add_argument(
            '--volume-epsilon', type=float, default=None, metavar='MM3',
            help='Under --mesh, report an intersection of at most this '
                 'volume as empty (default SOLID_TEST_VOLUME_EPSILON, else '
                 '0). The B-rep engine refuses it.')
        parser.add_argument(
            '--placement-quantum', type=float, default=None, metavar='MM',
            help='Merge two relative placements into one verdict-memo '
                 'question when they differ by less than this (default '
                 'SOLID_TEST_PLACEMENT_QUANTUM, else '
                 f'{DEFAULT_PLACEMENT_QUANTUM:g}). Accepted by both '
                 'engines; 0 restores the exact-bytes key.')
        parser.add_argument(
            '--verdict-store', action=argparse.BooleanOptionalAction,
            default=None,
            help='Keep every decided verdict in the build directory\'s '
                 '.verdicts and serve it to a later run asking the same '
                 'question of the same state (default '
                 'SOLID_TEST_VERDICT_STORE, else on). --no-verdict-store '
                 'computes every comparison and leaves the store alone.')
        parser.add_argument(
            '--jobs', type=int, default=None, metavar='N',
            help='Have assertNoSolidInterference compare up to N pairs of '
                 'parts at the same time and name every pair that shares a '
                 'place. Without it, it compares one pair after another and '
                 'stops at the first.')
        parser.add_argument('--all', action='store_true',
                            help='Test every model the project declares, '
                                 'as one run.')

    def handle(self, args):
        try:
            self.policy = resolve_comparison_policy(
                getattr(args, 'engine', None),
                getattr(args, 'volume_epsilon', None),
                getattr(args, 'placement_quantum', None),
                getattr(args, 'verdict_store', None),
                jobs=getattr(args, 'jobs', None))
        except ValueError as error:
            self.fail(str(error))
        set_comparison_policy(self.policy)
        _reset_placement_cache_for_run()
        if self.policy.engine == 'mesh':
            # Every pair a mesh run compares is compared on meshes, so the
            # run needs the mesh engine before it builds anything.
            try:
                require_mesh_engine(
                    'machinome test on the mesh engine',
                    "every pair the run compares is compared on the parts' "
                    'meshes')
            except MeshEngineUnavailable as error:
                self.fail(str(error))
            sys.stdout.write(
                'Comparing on the mesh engine (volume epsilon '
                f'{self.policy.volume_epsilon:g} mm³): verdicts are at '
                "tessellation precision, not the B-rep engine's.\n")
        self.failfast = args.failfast
        self.overrides = list(getattr(args, 'set', None) or [])
        if getattr(args, 'all', False):
            selections = self.select_all(args.path)
        else:
            path = self.resolve_path(args.path) if args.path else args.path
            try:
                selection = select_model(path)
            except ProjectManifestError as error:
                self.fail(str(error))
            selection.anchor()
            path = selection.reference
            try:
                klass, node_path, root = resolve_node(path)
                selections = [(klass, node_path, path, None)]
            except AmbiguousNodeError:
                # A bare file is the one reference deliberately allowed to
                # name several nodes when testing: the ones its companion
                # test cases declare, in the file's order, and no other. A
                # sub-assembly nobody tests is never built -- it may not
                # build alone. With nothing declared, every class it
                # defines, as before.
                root = project_root(path)
                node_path = os.path.realpath(path)
                module = import_module_from_path(node_path, root)
                candidates = _defined_classes(
                    node_path, module, AbstractBaseNode)
                declared = []
                for case_class in load_tests(node_path, root):
                    node_class = getattr(case_class, 'node', None)
                    if node_class is None:
                        self.fail(f"{case_class.__name__} must declare node; "
                                  "candidates: "
                                  + ', '.join(name for name, _ in candidates))
                    declared.append(node_class)
                selections = [(klass, node_path, f'{node_path}:{name}', None)
                              for name, klass in candidates
                              if not declared or klass in declared]
        # One run covers every selected node, and reports once: a file
        # reference naming several nodes is still a single test run, not one
        # run per node -- and neither is a walk over every declared model.
        start_time = time.time()
        try:
            for klass, node_path, reference, model in selections:
                if model is not None:
                    select_model(model.name).anchor()
                    root = read_project().root
                    if klass is None:
                        # The model did not resolve; that is its failure,
                        # counted once, and the walk goes on.
                        self.record_model_failure(model.name, node_path)
                        continue
                try:
                    self.node = self.build_node(
                        reference, fatal=model is None)
                except Exception as error:
                    if model is None:
                        raise
                    self.record_model_failure(model.name, error)
                    continue
                self.test_case = None
                self.test_cases = []
                candidates = _defined_classes(
                    node_path, import_module_from_path(node_path, root),
                    AbstractBaseNode)
                for case_class in load_tests(node_path, root):
                    declared = getattr(case_class, 'node', None)
                    if declared is None and len(candidates) != 1:
                        self.fail(f"{case_class.__name__} must declare node; candidates: "
                                  + ', '.join(name for name, _ in candidates))
                    if declared is not None and declared is not klass:
                        continue
                    case = case_class()
                    case.set_node(self.node)
                    self.test_cases.append(case)
                self.run_selection()
        except StopTestRun:
            pass
        finally:
            # Publish the verdicts this run decided however it ended:
            # --failfast, a model failure under --all, or an error.
            flush_verdict_store()
            _pair_workers.close()
        self.report(time.time() - start_time)
        if (self.num_failed or self.num_errors
                or self.num_unexpected_successes):
            sys.exit(1)

    def select_all(self, path):
        """Every declared model as a selection. A model whose reference does
        not resolve is carried as `(None, <error>, reference, model)`, so
        the run can count it as a failure without stopping."""
        if path:
            self.fail('--all takes no reference')
        try:
            project = read_project()
        except ProjectManifestError as error:
            self.fail(str(error))
        if not project.named:
            self.fail(f'{project.manifest} declares no models; --all walks '
                      f'a [tool.machinome.models] table')
        selections = []
        for model in project.models:
            select_model(model.name).anchor()
            try:
                klass, node_path, _ = resolve_node(model.reference)
            except Exception as error:
                selections.append((None, str(error), model.reference, model))
                continue
            selections.append((klass, node_path, model.reference, model))
        return selections

    def resolve_path(self, path):
        """Users and agents routinely hand `machinome test` the TEST file
        instead of the node file it exercises: `root/test_gear.py`
        instead of `root/gear.py`, or `root/test.py` instead of
        `root/__init__.py`. Map it back to the node file -- the mirror
        image of loader.load_test's node->test mapping -- so the run
        proceeds exactly as if the node path had been given. Only
        `machinome test` has an unambiguous reason to do this; `develop`
        and `snapshot` are left alone.
        """
        directory, filename = os.path.split(path)
        if filename == 'test.py':
            mapped_name = '__init__.py'
        elif filename.startswith('test_'):
            mapped_name = filename[len('test_'):]
        else:
            return path

        node_path = os.path.join(directory, mapped_name)
        if not os.path.exists(node_path):
            self.fail(f"No such node file: {node_path} (mapped from test path {path})")
        return node_path

    def record_model_failure(self, name, error):
        """Count one declared model that could not reach its tests."""
        self.num_tests += 1
        self.num_failed += 1
        if isinstance(error, Exception):
            reason = f'{type(error).__name__}: {error}'
        else:
            reason = str(error)
        sys.stderr.write(f"Error: model {name}: {reason}\n")
        if self.failfast:
            raise StopTestRun

    def build_node(self, path, time=0, fatal=True):
        try:
            node = load_node(path, overrides=getattr(self, 'overrides', None))
        except Exception as error:
            if fatal:
                self.fail(str(error))
            raise
        with project_build_lock():
            node.set_keyframe(time)
            node._prepare()
            node.build_stls()
        return node

    def ensure_node_class(self, path):
        """load_node blindly instantiates whatever class the loader
        finds for `path`; if the module defines no AbstractBaseNode
        subclass, the loader returns None and instantiating it raises
        a bare `TypeError: 'NoneType' object is not callable`. Check
        first so the failure is a clear, one-line, nonzero-exit error
        naming the path -- never that traceback."""
        real_path = os.path.realpath(path)
        module = import_module_from_path(real_path)
        try:
            klass = find_class(real_path, module, AbstractBaseNode)
        except AmbiguousNodeError as e:
            self.fail(str(e))
            return
        if klass is None:
            self.fail(f"No node class found in {path}")

    def fail(self, message):
        sys.stderr.write(f"Error: {message}\n")
        sys.exit(1)

    def run_selection(self):
        """Run one selected node: its own test methods, then every companion
        case bound to it. StopTestRun propagates, so --failfast stops the whole
        run and not merely the current node."""
        self.run_class_tests(self.node, self.node)
        for test_case in getattr(self, 'test_cases',
                                 [self.test_case] if self.test_case else []):
            self.test_case = test_case
            self.run_class_tests(test_case, self.node)

    def report(self, total_time):
        summary = (f"Ran {self.num_tests} tests in {total_time:.2f} seconds: "
                   f"{self.num_passed} passed, {self.num_failed} failed")
        # A default run whose error/skip/expected/unexpected counts are all
        # zero must print exactly today's line (ADR-090's discipline for
        # this output); "skipped" never inflects, the others do. Errors sit
        # beside the failures: they are the two counts that fail a run.
        if self.num_errors:
            noun = 'error' if self.num_errors == 1 else 'errors'
            summary += f", {self.num_errors} {noun}"
        if self.num_skipped:
            summary += f", {self.num_skipped} skipped"
        if self.num_expected_failures:
            noun = 'failure' if self.num_expected_failures == 1 else 'failures'
            summary += f", {self.num_expected_failures} expected {noun}"
        if self.num_unexpected_successes:
            noun = 'success' if self.num_unexpected_successes == 1 else 'successes'
            summary += f", {self.num_unexpected_successes} unexpected {noun}"
        policy = getattr(self, 'policy', ComparisonPolicy('brep', 0.0))
        notes = []
        if policy.engine == 'mesh':
            # A green fast run must never read as a B-rep one in a log.
            notes.append(f"mesh engine, volume epsilon "
                        f"{policy.volume_epsilon:g} mm³")
        if policy.placement_quantum != DEFAULT_PLACEMENT_QUANTUM:
            # The default run's output must stay byte-for-byte what it is
            # today (ADR-090); only a non-default quantum is worth a line.
            notes.append(f"placement quantum {policy.placement_quantum:g} mm")
        if not policy.verdict_store:
            # A served verdict is the verdict the same key produced, so a
            # run with the store on is not a different kind of run and says
            # nothing (ADR-156); only one without it is named.
            notes.append("verdict store off")
        if notes:
            summary += f" ({', '.join(notes)})"
        sys.stdout.write(f"\n{summary}\n")

    def run_tests(self):
        start_time = time.time()
        try:
            self.run_selection()
        except StopTestRun:
            pass
        self.report(time.time() - start_time)

    # node is kept as argument to be used for recursion into children later
    def run_class_tests(self, klass, node):
        # `klass` is sometimes the node INSTANCE (a node's own test
        # methods) and sometimes a companion test case; getattr finds a
        # class-level `@unittest.skip` either way, and the whole class
        # runs nothing -- not even its own set-up -- when it is marked.
        try:
            class_name = klass.__name__
        except AttributeError:
            class_name = klass.__class__.__name__
        if getattr(klass, '__unittest_skip__', False):
            self._skip_class(
                klass, class_name, getattr(klass, '__unittest_skip_why__', ''))
            return

        if hasattr(klass, "setUpClass"):
            try:
                klass.setUpClass()
            except unittest.SkipTest as e:
                # A skip declared in class set-up skips the class, exactly
                # as unittest's decoration on the class does.
                self._skip_class(klass, class_name, str(e))
                return
            except bdb.BdbQuit:
                raise
            except Exception:
                # Every method of the class is denied a verdict: each is
                # an error, the traceback printed once, and none runs.
                # tearDownClass would undo a set-up that never completed,
                # so it is not called -- what unittest does.
                text = traceback.format_exc()
                for method_name in dir(klass):
                    if method_name.startswith("test_"):
                        if callable(getattr(klass, method_name)):
                            self.num_tests += 1
                            self._record_error(f'{class_name}.{method_name}',
                                               'setUpClass', text)
                            text = None
                return

        for method_name in dir(klass):
            if method_name.startswith("test_"):
                method = getattr(klass, method_name)
                if callable(method):
                    self.num_tests += 1
                    self.run_test(klass, method_name, method, node)

        if hasattr(klass, "tearDownClass"):
            klass.tearDownClass()

    def _skip_class(self, klass, class_name, reason):
        """Report every test method of `klass` skipped with `reason`, none
        of them run: the class was declared skipped, by unittest's
        decoration or by its class set-up raising the skip exception."""
        for method_name in dir(klass):
            if method_name.startswith("test_"):
                method = getattr(klass, method_name)
                if callable(method):
                    self.num_tests += 1
                    sys.stdout.write(f"Running {class_name}.{method_name}")
                    sys.stdout.flush()
                    sys.stdout.write(
                        colored(f" skipped: {reason}\n", 'yellow'))
                    self.num_skipped += 1

    def _record_error(self, label, phase, text):
        """Report one test method as an ERROR: its `phase` of set-up
        raised, so the method never ran and has no verdict -- neither
        passed nor failed. The traceback `text` is printed when given.
        An error fails the run, so --failfast stops on it."""
        sys.stdout.write(f"Running {label}")
        sys.stdout.flush()
        sys.stdout.write(colored(f" ERROR! ({phase} raised)\n", 'red'))
        if text is not None:
            print(text)
        self.num_errors += 1
        if self.failfast:
            raise StopTestRun()

    def run_test(self, klass, name, method, node):
        node._testMethodName = name
        self.save_children_checkpoints(node)

        try:
            class_name = klass.__name__
        except AttributeError:
            class_name = klass.__class__.__name__

        set_up = True
        try:
            if hasattr(self.test_case, "setUp"):
                try:
                    self.test_case.setUp()
                except unittest.SkipTest as e:
                    # The commonest skip idiom: self.skipTest(...) in
                    # setUp. No instant of this method ever ran, so it
                    # is reported and counted exactly like a method that
                    # skipped itself.
                    sys.stdout.write(f"Running {class_name}.{name}")
                    sys.stdout.flush()
                    sys.stdout.write(colored(f" skipped: {e}\n", 'yellow'))
                    self.num_skipped += 1
                    return
                except bdb.BdbQuit:
                    set_up = False
                    raise
                except Exception:
                    # Any other exception is an error of this method: no
                    # instant runs, and tearDown, which would undo a
                    # set-up that never completed, is not called -- what
                    # unittest does.
                    set_up = False
                    self._record_error(f'{class_name}.{name}', 'setUp',
                                       traceback.format_exc())
                    return
            sys.stdout.write(f"Running {class_name}.{name}")
            sys.stdout.flush()
            expecting = getattr(
                method, '__unittest_expecting_failure__', False)
            step_pass = 0
            step_fail = 0
            step_skip = 0
            skip_reason = None
            # The first failing instant, its 1-based position among the
            # declared instants, and its traceback: the one a maker
            # reproduces, so the one reported. Later failures are counted.
            first_failure = None
            stopped = False
            declared = hasattr(method, 'testing_instants')
            instants = getattr(method, 'testing_instants', [0])
            for position, instant in enumerate(instants, start=1):
                real_failure = False
                try:
                    node.set_keyframe(instant)
                    method()
                    step_pass += 1
                    mark, color = '.', 'green'
                except bdb.BdbQuit:
                    print("Developer quit!")
                    return
                except unittest.SkipTest as e:
                    step_skip += 1
                    skip_reason = skip_reason or str(e)
                    mark, color = 's', 'yellow'
                except Exception:
                    if first_failure is None:
                        first_failure = (
                            instant, position, traceback.format_exc())
                    step_fail += 1
                    real_failure = not expecting
                    mark, color = '.', 'red'
                sys.stdout.write(colored(mark, color))
                sys.stdout.flush()
                # Every instant starts from clean children: a leaked
                # operation must not poison the following instants.
                self.restore_children_checkpoints(node)
                if self.failfast and real_failure:
                    stopped = position < len(instants)
                    break
            n = len(instants)
            if step_skip == n:
                # A skip takes precedence over the expectation, at
                # every instant of a marked method included -- what
                # unittest itself does.
                sys.stdout.write(
                    colored(f" skipped: {skip_reason}\n", 'yellow'))
                self.num_skipped += 1
            elif step_fail:
                if expecting:
                    sys.stdout.write(colored(" expected failure\n", 'yellow'))
                    self.num_expected_failures += 1
                else:
                    instant, position, text = first_failure
                    # Named in words, never by colour alone, for a method
                    # that declared its instants; one that declared none
                    # reads `FAIL!` as it always has.
                    note = ''
                    if declared:
                        note = f' at instant {_instant_text(instant)}'
                        if n > 1 and stopped:
                            note += (f' (--failfast stopped the sweep at '
                                     f'instant {position} of {n})')
                        elif n > 1:
                            note += f' ({step_fail} of {n} instants failed)'
                    sys.stdout.write(colored(f'FAIL!{note}\n', 'red'))
                    print(text)
                    self.num_failed += 1
                    if self.failfast:
                        raise StopTestRun()
            elif expecting:
                sys.stdout.write(colored('UNEXPECTED SUCCESS!\n', 'red'))
                self.num_unexpected_successes += 1
                if self.failfast:
                    raise StopTestRun()
            elif step_skip:
                sys.stdout.write(colored(
                    f" passed ({step_skip} of {n} instants skipped)\n",
                    'green'))
                self.num_passed += 1
            else:
                sys.stdout.write(colored(" passed\n", "green"))
                self.num_passed += 1
        finally:
            if set_up and hasattr(self.test_case, "tearDown"):
                self.test_case.tearDown()
            self.restore_children_checkpoints(node)

    def save_children_checkpoints(self, node):
        """Snapshot each child's exact operations list. The snapshots
        are held by the runner itself, so a test calling
        save_checkpoint() on a node cannot clobber the restore point;
        and they restore by content, so an operation INSERTED anywhere
        in the list (not just appended) is reverted too."""
        self._children_operations = {
            child: list(child.operations) for child in node.children
        }

    def restore_children_checkpoints(self, node):
        """Restore each child's operations by content, then re-place
        every joint it declares from the coordinates it holds -- never
        before the content restore, and never for the node under test
        itself, which `save_children_checkpoints` never snapshotted.

        The content restore is what reverts a leaked operation; the
        re-place is what makes the result agree with the coordinates
        again, including a child a running simulation posed with an
        UNTAGGED placement the content restore alone cannot make
        consistent (`checkpoint-the-joint`)."""
        from machinome.motion.joints import re_place_declared_joints

        for child, operations in getattr(
                self, '_children_operations', {}).items():
            child.operations[:] = list(operations)
            re_place_declared_joints(child)
