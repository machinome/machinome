# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""What a `machinome` invocation may import, and what it must still print.

Two things are under test here and they need opposite environments.

*What was imported* is only observable in a process that has not already
imported it, so those assertions run through `tests/import_probe.py` in a
fresh interpreter. Asserting on `sys.modules` in the test runner would
prove nothing: pytest has loaded the whole framework long before a test
body runs.

*What was printed* is a fidelity question, and the honest oracle for
"unchanged from today" is today's algorithm. `reference_parser` below is
the pre-change construction — import every command class, one subparser
each with its `__doc__` as help, the shared `path` positional when
`needs_node` — written out once, independently of the implementation. The
help tests compare `manage()` byte for byte against it, in-process, which
is legitimate because the help path is the one path allowed to load every
command anyway. Rendering both parsers in the same process also pins them
to the same terminal width, so the comparison says something about the
parser rather than about `COLUMNS`.
"""

import argparse
import importlib.metadata
import io
import json
import sys
from contextlib import redirect_stdout
from importlib import import_module
from unittest import TestCase, skipUnless
from unittest.mock import patch

from machinome.cli import COMMANDS, manage
from machinome.viewer import viewer
from machinome.viewer.web.bundle import has_bundle

from .contributed_commands import installed
from .import_probe import probe


#: Every command implementation module, spelled independently of the
#: registry: a test that read the registry to decide what may not be
#: imported would pass even if the registry lost an entry.
COMMAND_MODULES = {
    'machinome.manager.build',
    'machinome.manager.develop',
    'machinome.manager.test',
    'machinome.manager.snapshot',
    'machinome.manager.new',
    'machinome.manager.export',
    'machinome.manager.viewer',
    'machinome.manager.models',
    'machinome.manager.import_step',
    'machinome.manager.vet',
}

#: The order `machinome -h` lists commands in, and has listed them in since
#: the command-first flip (ADR-024); `vet` joined last (vet-the-project).
COMMAND_ORDER = ['build', 'develop', 'test', 'snapshot', 'new', 'export',
                 'viewer', 'models', 'import-step', 'vet']

MIGRATION_HINT = ('The CLI grammar changed in 0.4: commands come first. '
                  'Try: machinome {command} {path} [options]\n')

DISPATCH = 'from machinome.cli import manage; manage()\n'

#: The entry-point group a package contributes a command through, spelled
#: here rather than read from `machinome.cli`.
CONTRIBUTED_GROUP = 'machinome.commands'

_ENTRY_POINTS = importlib.metadata.entry_points


def no_contributed_commands(**params):
    """`importlib.metadata.entry_points` with nothing in the group of
    contributed commands: the help oracle below is the framework's, so the
    tests comparing against it read the group empty whatever the
    environment installs (OpenSpec change `commands-contributed-by-packages`).
    """
    if params.get('group') == CONTRIBUTED_GROUP:
        return importlib.metadata.EntryPoints(())
    return _ENTRY_POINTS(**params)


#: The probed interpreter's equivalent of `no_contributed_commands`.
NO_CONTRIBUTED_COMMANDS = """
import importlib.metadata

_entry_points = importlib.metadata.entry_points


def _no_contributed_commands(**params):
    if params.get('group') == 'machinome.commands':
        return importlib.metadata.EntryPoints(())
    return _entry_points(**params)


importlib.metadata.entry_points = _no_contributed_commands
"""


def contract_failures(entry, group=()):
    """What a contributed command's entry fails of the command contract,
    written independently of `machinome.cli`: an empty list when it meets
    it all. `group` is every entry of the group, for the one name per
    distribution."""
    failures = []
    if entry.name in COMMAND_ORDER:
        failures.append(f'{entry.name} is a framework command')
    if entry.dist.name == 'machinome':
        failures.append('the framework declares an entry')
    others = sorted({other.dist.name for other in group
                     if other.name == entry.name} - {entry.dist.name})
    if others:
        failures.append(f'{entry.name} is also contributed by '
                        f'{", ".join(others)}')
    try:
        command = getattr(import_module(entry.module), entry.attr)()
    except Exception as failure:
        failures.append(f'cannot be loaded: {type(failure).__name__}: '
                        f'{failure}')
        return failures
    if not (command.__doc__ or '').strip():
        failures.append('no docstring')
    if not callable(getattr(command, 'add_arguments', None)):
        failures.append('no add_arguments()')
    if not callable(getattr(command, 'handle', None)):
        failures.append('no handle()')
    if not isinstance(getattr(command, 'needs_node', None), bool):
        failures.append('needs_node is not declared as True or False')
    return failures


def reference_parser():
    """Build the argparse parser exactly as `manage()` built it before this
    change, importing every command eagerly.

    This is the oracle for "the help is unchanged", so it deliberately does
    not consult anything the implementation could get wrong. Returns the
    top-level parser and the per-command subparsers.
    """
    from machinome.manager.build import Build
    from machinome.manager.develop import Develop
    from machinome.manager.export import Export
    from machinome.manager.import_step import ImportStep
    from machinome.manager.models import Models
    from machinome.manager.new import New
    from machinome.manager.snapshot import Snapshot
    from machinome.manager.test import Test
    from machinome.manager.vet import Vet
    from machinome.manager.viewer import Viewer

    # Paired with a name explicitly, rather than derived from the class
    # (`Build` -> `build`): `ImportStep` -> `import-step` is not that
    # derivation, and every other command's name still matches its
    # class lower-cased, so nothing else changes shape.
    commands = [('build', Build()), ('develop', Develop()), ('test', Test()),
               ('snapshot', Snapshot()), ('new', New()), ('export', Export()),
               ('viewer', Viewer()), ('models', Models()),
               ('import-step', ImportStep()), ('vet', Vet())]

    # argparse derives `prog` from argv[0], and `manage()` lets it: the
    # reference has to be built under the same argv the comparison runs
    # under, or the usage lines differ for a reason that is not the change.
    with patch.object(sys, 'argv', ['machinome']):
        parser = argparse.ArgumentParser(description='Machinome')
        subparsers = parser.add_subparsers(
            dest='command',

            title='Commands',
            description='Pick an action to do on Node',
            help='use -h {command} for more options',
        )

    built = {}
    for name, command in commands:
        command_parser = subparsers.add_parser(name, help=command.__doc__)
        if getattr(command, 'needs_node', True):
            command_parser.add_argument(
                'path', nargs='?',
                type=str,
                metavar='reference',
                help='Node reference: a declared model name, package.module:Class, path/to/file.py, or path/to/file.py:Class',
            )
            # The root-parameter flag every node-scoped command shares
            # (spec `cli`, root parameter overrides), part of the shape.
            command_parser.add_argument(
                '--set', action='append', default=[], metavar='NAME=VALUE',
                help='Set a declared parameter of the root node, parsed by '
                     'its kind (repeatable)',
            )
        command.add_arguments(command_parser)
        built[name] = command_parser

    return parser, built


def run_help(*argv):
    """Capture what `manage()` prints for a help invocation."""
    stdout = io.StringIO()
    with patch.object(sys, 'argv', ['machinome', *argv]):
        with redirect_stdout(stdout):
            try:
                manage()
            except SystemExit as stop:
                assert stop.code in (None, 0), stop.code
    return stdout.getvalue()


def option_strings(parser):
    """Every option spelling a parser lists, `-h` included: an option kept
    only to be refused, hidden from the help (the snapshot's former
    `--renderer`, `viewer-seam`), is not listed."""
    return {string for action in parser._actions
            if action.help != argparse.SUPPRESS
            for string in action.option_strings}


class CommandImportIsolationTest(TestCase):
    """A command's process imports that command's module and no other's."""

    def test_importing_the_cli_loads_no_command_module(self):
        result = probe('import machinome.cli\n')

        self.assertEqual(result.status, 0, result.stderr)
        self.assertEqual(
            sorted(result.imported_under('machinome.manager')
                   & COMMAND_MODULES),
            [])
        # The group of contributed commands is read inside the function
        # that reads it, never at the CLI's import.
        self.assertFalse(result.imported('importlib.metadata'))

    def test_dispatching_viewer_loads_only_the_viewer_command(self):
        result = probe(DISPATCH, argv=['viewer'])

        self.assertTrue(result.imported('machinome.manager.viewer'),
                        result.stderr)
        self.assertEqual(
            sorted(COMMAND_MODULES & result.modules),
            ['machinome.manager.viewer'])

    @skipUnless(has_bundle(), 'machinome-viewer not installed')
    def test_dispatching_viewer_still_reports_the_bundle(self):
        """Loading less must not mean answering differently."""
        result = probe(DISPATCH, argv=['viewer'])

        self.assertEqual(result.status, 0, result.stderr)
        report = json.loads(result.stdout)
        # Four keys are the framework's own contract with the viewer, and
        # the report may carry more of the viewer's own -- a viewer
        # released before `documentVersions` existed does not carry it.
        # So the oracle for "unchanged" is what the installed viewer says
        # in THIS process, where every command module is loaded already.
        self.assertLessEqual({'apiVersion', 'index', 'path', 'version'},
                             set(report))
        self.assertEqual(report,
                         json.loads(json.dumps(viewer('web').describe())))
        self.assertIsInstance(report['apiVersion'], int)
        # The report is asked of the web viewer through the seam
        # (`viewer-seam`); the viewer's server, capture and staging, its
        # web framework and its browser driver never load here.
        self.assertTrue(result.imported('machinome.viewer.web'))
        for name in ('machinome.viewer.web.server',
                     'machinome.viewer.web.capture',
                     'machinome.viewer.web.stage',
                     'machinome.viewer.web.session',
                     'fastapi', 'uvicorn', 'playwright'):
            with self.subTest(module=name):
                self.assertFalse(result.imported(name))

    @skipUnless(has_bundle(), 'machinome-viewer not installed')
    def test_the_describe_verb_answers_as_the_report_does(self):
        """`machinome viewer describe` prints the bytes `machinome viewer`
        prints and imports no more (`viewer-command`)."""
        bare = probe(DISPATCH, argv=['viewer'])
        result = probe(DISPATCH, argv=['viewer', 'describe'])

        self.assertEqual(result.status, 0, result.stderr)
        self.assertEqual(result.stdout, bare.stdout)
        self.assertTrue(result.imported('machinome.viewer.web'))
        for name in ('machinome.viewer.web.server',
                     'machinome.viewer.web.capture',
                     'machinome.viewer.web.stage',
                     'machinome.viewer.web.session',
                     'fastapi', 'uvicorn', 'playwright', 'cadquery',
                     'trimesh', 'solid2'):
            with self.subTest(module=name):
                self.assertFalse(result.imported(name))

    def test_a_command_s_help_imports_no_viewer(self):
        for argv in (['-h'], ['snapshot', '-h'], ['develop', '-h'],
                     ['viewer', '-h'], ['viewer', 'capture', '-h']):
            with self.subTest(argv=argv):
                result = probe(DISPATCH, argv=argv)
                self.assertEqual(result.status, 0, result.stderr)
                self.assertFalse(result.imported('machinome.viewer.web'))
                self.assertFalse(
                    result.imported('machinome.viewer.open' 's' 'cad'))

    def test_dispatching_new_loads_only_the_new_command(self):
        """`new` is the non-node command, and takes the other branch of the
        `needs_node` seam; it must be as isolated as `viewer`."""
        result = probe(DISPATCH, argv=['new', '-h'])

        self.assertEqual(result.status, 0, result.stderr)
        self.assertEqual(sorted(COMMAND_MODULES & result.modules),
                         ['machinome.manager.new'])


class NamesAloneTest(TestCase):
    """The migration guard and the choice validation know command names.
    Neither has any reason to load a command, and neither may."""

    def test_legacy_grammar_exits_two_without_loading_a_command(self):
        result = probe(DISPATCH, argv=['somefile.py', 'develop'])

        self.assertEqual(result.status, 2)
        self.assertEqual(result.stderr, MIGRATION_HINT)
        self.assertEqual(result.stdout, '')
        self.assertEqual(sorted(COMMAND_MODULES & result.modules), [])

    def test_unknown_command_names_the_valid_commands(self):
        result = probe(DISPATCH, argv=['frobnicate'])

        self.assertNotEqual(result.status, 0)
        for name in COMMAND_ORDER:
            self.assertIn(name, result.stderr)
        self.assertEqual(sorted(COMMAND_MODULES & result.modules), [])


class HelpFidelityTest(TestCase):
    """Help output is unchanged: byte for byte against the eager parser.

    The oracle is the framework's own commands, so every test here reads
    the group of contributed commands empty: a package installed beside the
    framework adds its command to the help, which these tests do not
    describe (tests/test_cli_contributed.py does).
    """

    def setUp(self):
        patcher = patch('importlib.metadata.entry_points',
                        no_contributed_commands)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_top_level_help_is_byte_identical(self):
        parser, _ = reference_parser()

        self.assertEqual(run_help('-h'), parser.format_help())

    def test_no_subcommand_still_prints_the_same_help(self):
        parser, _ = reference_parser()

        self.assertEqual(run_help(), parser.format_help())

    def test_top_level_help_lists_every_command_with_its_docstring(self):
        """The byte comparison above would also pass if the reference and
        the implementation were both wrong. Name the seven explicitly.

        Whitespace is discarded on both sides because argparse wraps help
        text, and wrapping may break a word on its hyphen (`machinome`
        becomes `solid-\\nnode`). What is asserted is that each name is
        followed by its own docstring.
        """
        help_text = ''.join(run_help('-h').split())

        for name in COMMAND_ORDER:
            module, class_name, _ = COMMANDS[name]
            command = getattr(import_module(module), class_name)
            expected = name + ''.join(command.__doc__.split())
            self.assertIn(expected, help_text, name)

    def test_help_lists_the_commands_in_registry_order(self):
        self.assertEqual(list(COMMANDS), COMMAND_ORDER)
        self.assertIn(','.join(COMMAND_ORDER), run_help('-h'))

    def test_per_command_help_is_byte_identical(self):
        _, reference = reference_parser()

        for name in COMMAND_ORDER:
            with self.subTest(command=name):
                self.assertEqual(run_help(name, '-h'),
                                 reference[name].format_help())

    def test_develop_help_lists_every_option_develop_accepts(self):
        self._assert_options_listed('develop')

    def test_snapshot_help_lists_every_option_snapshot_accepts(self):
        self._assert_options_listed('snapshot')

    def _assert_options_listed(self, name):
        """Read the option set off the command class itself, then require
        every spelling to appear in what `solid <command> -h` prints. The
        two commands checked this way are the ones with the largest and
        most conditional option sets."""
        _, reference = reference_parser()
        printed = run_help(name, '-h')

        expected = option_strings(reference[name])
        self.assertGreater(len(expected), 1, name)
        for option in expected:
            self.assertIn(option, printed, option)


class RegistryConformanceTest(TestCase):
    """The registry names modules and classes as strings, so a rename or a
    move now fails when that one command is invoked rather than when the
    CLI is imported. This walks every entry once so the whole table is
    proved in one place instead of in production."""

    def test_every_entry_resolves_and_honours_the_duck_typed_contract(self):
        for name, (module, class_name, _) in COMMANDS.items():
            with self.subTest(command=name):
                command_class = getattr(import_module(module), class_name)
                # A command name may hyphenate ('import-step') where a
                # Python class name cannot: the class name lower-cased
                # is the name with its hyphens removed, not the name
                # itself.
                self.assertEqual(class_name.lower(),
                                 name.replace('-', ''))

                command = command_class()
                self.assertTrue(command.__doc__,
                                'the docstring is the subparser help')
                self.assertTrue(callable(command.add_arguments))
                self.assertTrue(callable(command.handle))
                self.assertIsInstance(getattr(command, 'needs_node', True),
                                      bool)

    def test_the_group_is_named_machinome_commands(self):
        from machinome import cli

        self.assertEqual(cli.COMMAND_GROUP, CONTRIBUTED_GROUP)

    def test_every_contributed_entry_resolves_and_honours_the_contract(self):
        """Every command a package installed in this environment contributes
        meets the contract, as the table's are walked above.

        The workspace installs the skills package, the movie package and the
        studio, so this walks their entries `skills` (change `join-skills`),
        `movie` (change `join-movie`) and `studio` (change `join-studio`)."""
        group = importlib.metadata.entry_points(group=CONTRIBUTED_GROUP)
        for entry in group:
            with self.subTest(command=entry.name, dist=entry.dist.name):
                self.assertEqual(contract_failures(entry, group), [])

    def test_the_contract_walk_reads_a_fake_distribution(self):
        """The walk above, proved on fakes: it finds the faults it is
        there to find."""
        fakes = ('fake-film', 'fake-bare', 'fake-gone', 'fake-shadow')
        with installed(*fakes):
            group = importlib.metadata.entry_points(group=CONTRIBUTED_GROUP)
            # The fakes' distributions alone: the suite's environment
            # installs real contributors beside them (`join-skills`).
            failures = {entry.dist.name: contract_failures(entry, group)
                        for entry in group if entry.dist.name in fakes}

        self.assertEqual(failures, {
            'fake-film': [],
            'fake-bare': [
                'no docstring', 'no add_arguments()', 'no handle()',
                'needs_node is not declared as True or False'],
            'fake-gone': [
                "cannot be loaded: ModuleNotFoundError: No module named "
                "'machinome_fake_gone'"],
            'fake-shadow': ['build is a framework command'],
        })

    def test_every_needed_module_imports(self):
        # The third column names the one node type a command needs beyond
        # its own implementation (OpenSpec changes `lean-install` and
        # `openscad-out`), whose module the table of supported node types
        # loads; with every extra installed, as the suite runs, each must
        # import.
        from machinome.node import supported
        needed = {name: needs for name, (_, _, needs) in COMMANDS.items()}

        self.assertEqual({name: needs for name, needs in needed.items()
                          if needs is not None},
                         {'import-step': 'step'})
        for name, needs in needed.items():
            if needs is not None:
                with self.subTest(command=name):
                    self.assertEqual(supported.load(needs).__name__,
                                     f'machinome.node.{needs}')


#: Refuse `cadquery` in the probed interpreter, the way an install without
#: the `step` extra does (tests/brep_engine_absent.py's finder, inline).
CADQUERY_ABSENT = """
import sys


class _CadQueryAbsent:

    def find_spec(self, name, target=None, path=None):
        if name == 'cadquery' or name.startswith('cadquery.'):
            raise ModuleNotFoundError(
                "No module named 'cadquery'", name='cadquery')
        return None


sys.meta_path.insert(0, _CadQueryAbsent())
"""

#: Every leaf module under the node package (the `node-model` table).
LEAF_MODULES = {f'machinome.node.{name}' for name in (
    'cadquery', 'build123d', 'step', 'molejo', 'solid2', 'openscad', 'jscad',
    'stl', 'blender')}


class CommandNeedsTest(TestCase):
    """A command that needs an extra is listed without it and answered by
    it (`cli` capability, "A command that needs an extra is answered by the
    extra")."""

    def test_help_lists_import_step_without_its_extra(self):
        result = probe(CADQUERY_ABSENT + NO_CONTRIBUTED_COMMANDS + DISPATCH,
                       argv=['-h'])

        self.assertEqual(result.status, 0, result.stderr)
        self.assertIn('import-step', result.stdout)
        self.assertNotIn('Traceback', result.stderr)
        self.assertFalse(result.imported('machinome.node.step'))

    def test_help_imports_no_needed_module(self):
        result = probe(DISPATCH, argv=['-h'])

        self.assertEqual(result.status, 0, result.stderr)
        self.assertFalse(result.imported('machinome.node.step'))
        self.assertFalse(result.imported('cadquery'))

    def test_a_command_needing_no_module_imports_no_leaf(self):
        result = probe(DISPATCH, argv=['viewer'])

        self.assertEqual(result.modules & LEAF_MODULES, set())


class VerdictStoreImportWeight(TestCase):
    """The verdict store adds no metadata, platform or kernel import to the
    paths that avoid one (design.md §5, §6 of persistent-verdict-memo).

    Its stamp reads distribution metadata and the platform, but only inside
    the stamp function at the first store use; its directory name lives in
    `machinome._artifact`, so the builder's sweep exemption brings the store
    module onto no `build`, `develop`, `export` or `snapshot` path.
    """

    WATCHED = ('importlib.metadata', 'platform', 'cadquery', 'OCP',
               'manifold3d', 'machinome.engine.mesh', 'trimesh', 'molejo')

    #: What a `machinome build -h` dispatch loaded of WATCHED at bf24687,
    #: before this change (task 1.4): the ceiling it must stay under.
    BUILD_BASELINE = {'importlib.metadata', 'platform'}

    def test_importing_the_store_module_adds_none_of_them(self):
        result = probe('import machinome._verdict_store\n').check()
        for name in self.WATCHED:
            added = {module for module in result.added
                     if module == name or module.startswith(f'{name}.')}
            self.assertEqual(added, set(),
                             f'importing the store module imported {name}')

    def test_a_build_dispatch_loads_no_store_module(self):
        # A guard, green before this change: it must stay green.
        result = probe(DISPATCH, argv=['build', '-h']).check()
        self.assertTrue(result.imported('machinome.core.builder'))
        self.assertFalse(result.imported('machinome._verdict_store'))
        loaded = {name for name in self.WATCHED if result.imported(name)}
        self.assertLessEqual(loaded, self.BUILD_BASELINE)
