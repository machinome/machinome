"""Shared paths for the machinome-movie suite.

The fixture project is put on `sys.path` once, as the command line puts a
project there, so its model and its movies import by their project names.

The tests that wait for a later task are read from the package's one
waiting list, `machinome/movie/js/waiting.json`, which the Node runner
reads too: a test file on it is not collected, a test on it is skipped
with the task it waits for and why, and nothing else is skipped here.
"""

import json
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
PYTHON = TESTS.parent
# The Node side's directory inside the package, which holds the fixture
# documents and the schema both runtimes read (change `join-movie`).
REPOSITORY = PYTHON / 'machinome' / 'movie' / 'js'
PROJECT = TESTS / 'fixtures' / 'project'
FIXTURES = REPOSITORY / 'fixtures'
SCHEMA = REPOSITORY / 'schema' / 'machinome-movie-0.2.json'

if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

#: Each test of this suite on the waiting list, by its id from the package
#: (a file, or a file and a test), with the task it waits for and why.
WAITING = {test: f"waits for task {entry['task']}: {entry['why']}"
           for entry in json.loads((REPOSITORY / 'waiting.json').read_text())['waiting']
           for test in entry['tests'] if test.startswith('tests/')}

collect_ignore = [test.removeprefix('tests/') for test in WAITING if '::' not in test]


def pytest_collection_modifyitems(items):
    for item in items:
        if item.nodeid in WAITING:
            item.add_marker(pytest.mark.skip(reason=WAITING[item.nodeid]))


@pytest.fixture
def project():
    return PROJECT
