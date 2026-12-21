# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""No name in the framework says what sort of machine something is.

Every machine is simulated the same way, so the framework's source, its
tests and its tools are read for the identifiers that said otherwise --
the kinds a machine was, and the declarations of a time base -- and each
one found fails, by file and line. The words are spelled in one place
besides this file: the table of refusals, which refuses each where a
developer still writes it (`machinome/simulation/refusals.py`), and its
test. Prose that uses "posed" or "running" as ordinary words is not read
for.

Read: the text of every file but a JSON document, and the path of every
Python module and every directory, a module's name being an identifier
too. A JSON file is a published document or the conformance corpus,
whose form changes with the document's.

Two spellings are left to that change, each of the published document
and not of the code: the quoted name of the document's block, and the
constant naming the version a document with that block declares.

The names a test writes are imported from `machinome.simulation`, and
what a run returns and raises from nowhere: that is read here too.
"""

import re
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]

#: The three trees read, under the framework's package.
TREES = ('machinome', 'tests', 'tools')

#: The identifiers that say what sort of machine something is.
IDENTIFIERS = re.compile(
    'clock' 'ed|Clock' 'ed|CLOCK' 'ED|un' 'timed|UN' 'TIMED|mecha'
    'nistic|event_' 'driven|event-' 'driven|running_' 'root|Run'
    r'Binder|Time\.run' r'ning|Time\.ela' r'psed|Time\(lo' 'op')

#: The table of refusals and its test, which spell the words, and this
#: file.
SPELLED = frozenset((
    'machinome/simulation/refusals.py',
    'tests/test_machine_refusals.py',
    'tests/test_machine_names.py',
))

#: What the published document still spells: the quoted name of its
#: block, and the constant of the version that declares it.
DOCUMENT = re.compile(
    '[\'"`]clock' 'ed[\'"`.]|CLOCK' 'ED_DOCUMENT_VERSION')

#: Names another package's committed files still hold, by the file of
#: this one that spells them: the fixture classes and the folders of the
#: documents the viewer keeps and the framework's tests compare with
#: byte for byte (a class's name is in its machine's identity), the
#: receipt's field naming the identity, the page of the manual a chapter
#: is, the class of the viewer's panel a page is read for, and the names
#: the viewer's capture stage calls the document's producer by. Each goes
#: when the viewer's fixtures, its page and its stage, and the manual,
#: are written for the one document.
PINNED = {
    'tests/color_project/model.py':
        r'\b(Clock' r'ed|InvalidClock' r'ed|Clock' r'edStateColor)\b',
    'tests/color_project/export_fixtures.py':
        r'\b(Clock' r'ed|InvalidClock' r'ed|Clock' r'edStateColor|clock'
        r'ed_identity|invalid-clock' r'ed|clock' r'ed-state)\b',
    'tests/when_project/export_fixtures.py': r'\bclock' r'ed_identity\b',
    'tests/test_when.py':
        r'\b(Clock' r'ed|InvalidClock' r'ed|Clock' r'edStateColor|invalid-clock'
        r'ed|clock' r'ed-state)\b',
    'tests/test_material_document.py':
        r'\b(Clock' r'ed|InvalidClock' r'ed|Clock' r'edStateColor)\b',
    'tests/test_state_color.py':
        r'\b(Clock' r'ed|InvalidClock' r'ed|Clock' r'edStateColor)\b',
    'tests/test_docs_structure.py': r'\b09-clock' r'ed\b',
    'tests/test_model_app.py': r'\bclock' r'ed-controls\b',
    # What the viewer package's capture stage calls the producer by.
    'machinome/core/serializer.py':
        r'^def compiled_clock' r'ed\(node\):$|\bclock' r'ed=None\b'
        r'|\bif clock' r'ed is not None:$|= clock' r'ed$',
}

#: Files whose text is not read: binaries, and JSON documents.
UNREAD = frozenset(('.json', '.stl', '.step', '.stp', '.3mf', '.png',
                    '.jpg', '.glb', '.gz', '.zip', '.pyc', '.lock'))


def walked():
    """Every file and directory of the three trees, by path relative to
    the package, built artefacts and caches left out."""
    for tree in TREES:
        for path in sorted((ROOT / tree).rglob('*')):
            relative = path.relative_to(ROOT)
            if any(part.startswith(('_build', '__pycache__', '.'))
                   or part == 'node_modules' for part in relative.parts):
                continue
            yield path, relative.as_posix()


def offences():
    """Each identifier found, as `path:line: text`."""
    found = []
    for path, relative in walked():
        if path.is_dir() or path.suffix == '.py':
            if IDENTIFIERS.search(relative):
                found.append(f'{relative}: the path')
        if path.is_dir() or relative in SPELLED:
            continue
        if path.suffix in UNREAD:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        pinned = PINNED.get(relative)
        for number, line in enumerate(text.splitlines(), 1):
            read = DOCUMENT.sub('', line)
            if pinned is not None:
                read = re.sub(pinned, '', read.strip())
            if IDENTIFIERS.search(read):
                found.append(f'{relative}:{number}: {line.strip()}')
    return found


class NoKindInTheNamesTest(TestCase):

    def test_no_identifier_says_what_sort_of_machine_something_is(self):
        found = offences()
        self.assertEqual(found, [], f'{len(found)} found:\n'
                         + '\n'.join(found[:200]))


class WhereTheNamesAreTest(TestCase):
    """Ruling 2 and ruling 16: the two names a test writes, at one
    module; what a run returns and raises, at none."""

    def test_the_two_names_are_exported_by_the_simulation(self):
        import machinome.simulation as simulation

        for name in ('MachineError', 'MachineSnapshot'):
            with self.subTest(name=name):
                self.assertIn(name, simulation.__all__)
                self.assertIsInstance(getattr(simulation, name), type)

    def test_no_public_module_exports_them(self):
        """Each module of the framework that names one of the two in its
        `__all__` is `machinome.simulation` itself."""
        found = []
        for path, relative in walked():
            if (path.suffix != '.py' or not relative.startswith('machinome/')
                    or relative == 'machinome/simulation/__init__.py'):
                continue
            text = path.read_text(encoding='utf-8')
            for match in re.finditer(r'__all__\s*=\s*[\[(]([^\])]*)', text):
                if re.search(r'Machine(Error|Snapshot)', match.group(1)):
                    found.append(relative)
        self.assertEqual(found, [])

    def test_what_a_run_returns_and_raises_is_exported_by_none(self):
        import machinome.simulation as simulation

        for name in ('Run', 'Commit', 'Stop', 'TooManyEvents'):
            with self.subTest(name=name):
                self.assertNotIn(name, simulation.__all__)

    def test_too_many_events_is_caught_as_a_machine_error(self):
        from machinome.simulation import MachineError
        from machinome.simulation.solving import TooManyEvents

        self.assertTrue(issubclass(TooManyEvents, MachineError))
