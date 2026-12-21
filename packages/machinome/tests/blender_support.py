# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""What the Blender node package's tests share: the guard that skips the
tests needing Blender where no `blender` command is on PATH, and the
fixtures Blender writes (OpenSpec change `wrap-a-blend-part`, design.md
Decisions 10 and 11)."""

import os
import shutil
import subprocess
from unittest import skipUnless

#: The `blender` command the tests that need Blender run, or None.
BLENDER = shutil.which('blender')

#: Skips a test, or a test class, where there is no Blender to run.
requires_blender = skipUnless(BLENDER, 'the blender command is not on PATH')

TESTS = os.path.dirname(os.path.realpath(__file__))
GENERATOR = os.path.join(TESTS, 'blend_fixtures.py')
PROJECT = os.path.join(TESTS, 'blend_project')

_written = False


def _generate(*arguments):
    """Run the fixture generator through Blender, writing into the project;
    fail with Blender's output when it does."""
    completed = subprocess.run(
        [BLENDER, '--background', '--factory-startup', '--disable-autoexec',
         '--python-exit-code', '1', '--python', GENERATOR, '--', PROJECT,
         *arguments],
        capture_output=True, text=True, errors='replace', timeout=300)
    if completed.returncode != 0:
        raise RuntimeError(
            f'tests/blend_fixtures.py failed in Blender (exit status '
            f'{completed.returncode}):\n{completed.stderr[-4000:]}'
            f'{completed.stdout[-4000:]}')


def write_fixtures():
    """Write every `.blend` of the fixture project, once per process."""
    global _written
    if BLENDER is None or _written:
        return
    _generate()
    _written = True


def write_edited(size):
    """Rewrite `edited.blend` with a cube `size` millimetres on a side."""
    _generate('edited', str(size))


def write_painted(colour):
    """Rewrite `painted.blend` with its material's base colour the sRGB
    `colour`, written `RRGGBB`."""
    _generate('painted', colour)
