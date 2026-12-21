# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Skip, by name and with its reason, every test of a file on the waiting
list (`waiting.py`)."""

from pathlib import Path

import pytest

from tests.waiting import WAITING

PACKAGE = Path(__file__).resolve().parent.parent


def pytest_collection_modifyitems(config, items):
    for item in items:
        path = Path(str(item.fspath)).resolve().relative_to(PACKAGE).as_posix()
        if path in WAITING:
            waits_for, why = WAITING[path]
            item.add_marker(pytest.mark.skip(reason=f'waits for {waits_for}: {why}'))
