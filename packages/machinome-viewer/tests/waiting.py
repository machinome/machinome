# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The test files that wait, each with what it waits for and why.

`conftest.py` skips every test of a file on this list, by name, with its
reason; nothing else is skipped there. A file comes off the list when
what it waits for has come (OpenSpec `unify-the-simulation-model`, task
4.19).
"""

#: By test file, from the package's root: what it waits for, and why.
WAITING = {
    'tests/test_lock_document.py': (
        "the pin tumbler lock project's migration to the one model",
        "its fixture is the lock project's own published build, a version 5 "
        "program no script here writes, and no corpus document or framework "
        "fixture shows its interlock: the plug turns only while five pins "
        "stand at the shear line, read through bindings, and the turned "
        "plug captures the key. A bound reading another coordinate is shown "
        "in a browser on the calculator's freeze (test_calculator_document)."),
}
