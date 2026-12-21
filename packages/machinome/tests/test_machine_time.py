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
from machinome.simulation.solving import TooManyEvents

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

    def test_the_identity_and_the_document_name_the_clock(self):
        """The clock is in every bank, every identity lists it and every
        document names it `time`."""
        sim = Sim(Counter())
        self.assertIn('\nclock time\n', sim._machine.described())
        self.assertEqual(sim._machine.published()['clock'], 'time')


class LongRunTest(BaseNodeTest):
    """Ruling 20: a run is never refused for the time it covers or for
    the events that time honestly holds. The count guards against a
    machine that never settles, events of one relation with no time
    passing between them, which is refused by name with nothing
    committed."""

    def test_a_thousand_turns_of_a_crank_in_a_second(self):
        from .test_machine_solver import Endless

        sim = Sim(Endless())
        sim.signal('crank', by=360.0 * 1001)
        ran = sim.run(1)
        self.assertEqual(len(ran.commits), 1001)
        self.assertEqual(sim.state['value'], 1001)

    def test_a_relation_that_fires_again_as_soon_as_it_has_fired(self):
        from .machine_project.refiring import Refiring

        sim = Sim(Refiring())
        sim.signal('crank', to=10.0)
        before = (sim.state, sim.snapshot())
        with self.assertRaises(TooManyEvents) as caught:
            sim.run(1)
        message = str(caught.exception)
        self.assertIn('(crank, mark) commits mark', message)
        self.assertIn('fires again', message)
        self.assertIn('no time passing', message)
        self.assertIn('1000', message)
        self.assertNotIn('shorter runs', message)
        self.assertEqual((sim.state, sim.snapshot()), before)

    def test_a_signal_of_zero_duration_across_a_thousand_surfaces(self):
        from .test_machine_solver import Endless

        sim = Sim(Endless())
        sim.signal('crank', by=360.0 * 1001, duration=0)
        before = (sim.state, sim.snapshot())
        with self.assertRaises(TooManyEvents) as caught:
            sim.run(0)
        message = str(caught.exception)
        self.assertIn("'crank'", message)
        self.assertIn('zero duration', message)
        self.assertIn('duration=', message)
        self.assertNotIn('shorter runs', message)
        self.assertEqual((sim.state, sim.snapshot()), before)
        # The same travel over a second is admitted.
        sim = Sim(Endless())
        sim.signal('crank', by=360.0 * 1001, duration=1)
        self.assertEqual(len(sim.run(1).commits), 1001)
