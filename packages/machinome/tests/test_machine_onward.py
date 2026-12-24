# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A run goes on from where an event left it, never back.

An event is landed in one name, exactly, and every other name is put at
the same fraction of the piece, which rounds. Two events of different
names at one place, one after the other, are where the rounding shows: an
input the first landed must not stand behind that landing at the second,
or it crosses the same surface again.
"""

import unittest

from machinome.simulation import Sim

from .base import BaseNodeTest
from .machine_project.crest import CREST, HalfNut


class OnwardTest(BaseNodeTest):

    def closed(self, to, seconds):
        """The lever brought to `to`, and the nut given time to fall: at
        the fastest the lever outruns it."""
        sim = Sim(HalfNut())
        sim.signal('lever', to=to, duration=seconds)
        return sim, (*sim.run(seconds).commits, *sim.run(0.2).commits)

    def test_the_nut_falls_once_at_every_speed_of_the_hand(self):
        """160 closings, five of which met the rounding and never settled."""
        for to in (0.05, 0.1, 0.3, 1):
            for step in range(1, 41):
                with self.subTest(to=to, seconds=step / 20):
                    sim, commits = self.closed(to, step / 20)
                    self.assertEqual(
                        (sim.state['pressed'], sim.state['seated']), (1, 1))
                    self.assertEqual(len(commits), 2)

    def test_no_input_stands_behind_the_event_before(self):
        for to, seconds in ((0.3, 0.85), (0.3, 1.75), (1, 1.55),
                            (1, 0.3)):
            with self.subTest(to=to, seconds=seconds):
                _sim, (pressed, seated) = self.closed(to, seconds)
                self.assertGreater(pressed.signals['lever'], CREST)
                self.assertGreaterEqual(seated.signals['lever'],
                                        pressed.signals['lever'])
                self.assertGreaterEqual(seated.time, pressed.time)


if __name__ == '__main__':
    unittest.main()
