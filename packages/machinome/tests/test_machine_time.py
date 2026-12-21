# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Every machine has a clock.

The clock is banked as `time`, in seconds from `0.0`, on every machine,
whatever its root declares: a test reads it as `sim.time` and in
`sim.state`, opens a session at an instant with `state={'time': ...}`,
and a snapshot, `restore` and `reset` carry it with the rest of the
bank. Only a run moves it.
"""

from machinome.simulation import Sim

from .base import BaseNodeTest
from .machine_project.counter import Counter


class ClockTest(BaseNodeTest):
    """A root with a `State` and no time base banks its clock."""

    def test_the_clock_is_in_the_bank_at_zero(self):
        sim = Sim(Counter())
        self.assertEqual(sim.state, {'crank': 0, 'tens': 0, 'time': 0.0,
                                     'units': 0})
        self.assertEqual(sim.time, 0.0)

    def test_a_session_opens_at_an_instant(self):
        sim = Sim(Counter(), state={'time': 2.0, 'units': 3})
        self.assertEqual(sim.time, 2.0)
        self.assertEqual(sim.state['time'], 2.0)
        self.assertEqual(sim.state['units'], 3)

    def test_a_snapshot_restore_and_reset_carry_the_clock(self):
        at_rest = Sim(Counter()).snapshot()
        self.assertEqual(at_rest.values['time'], 0.0)
        sim = Sim(Counter(), state={'time': 2.0})
        self.assertEqual(sim.snapshot().values['time'], 2.0)
        sim.restore(at_rest)
        self.assertEqual(sim.time, 0.0)
        self.assertEqual(sim.state['time'], 0.0)
        # The initial snapshot is the bank the session opened at.
        sim.reset()
        self.assertEqual(sim.time, 2.0)
        self.assertEqual(sim.state['time'], 2.0)

    def test_the_identity_does_not_change(self):
        """The clock is in every bank, and what a machine publishes is
        left as it is until the document says otherwise."""
        sim = Sim(Counter())
        self.assertNotIn('\nclock ', sim._machine.described())
        self.assertIsNone(sim._machine.published()['clock'])
