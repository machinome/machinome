# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A simulation publishes its machine's identity.

The export's manifest carries `machine.identity`, and a consumer recording a
take through `Sim` compares it with the identity of the machine it
recorded over, so a take made over a machine that differs from the export's
is refused when it is recorded. The originating consumer is Videomaker's
recording of a calculator with a `State` (OpenSpec change ``sim-identity``).
"""

import json
import os
import pickle
from unittest.mock import patch

from machinome.core.export import export_node
from machinome.motion.joints import Revolute
from machinome.node.assembly import AssemblyNode
from machinome.simulation import Driver, Sim, State
from machinome.simulation.executor import Machine
from machinome.units.label import Label

from .base import BaseNodeTest
from .machine_project.counter import Counter, DIGIT, advance, strokes
from .machine_project.parts import Dial
from .machine_project.units import Scaled
from .test_machine_publication import built

def moved(sim, input_id, **words):
    """`input_id` signalled, and run for its one second."""
    sim.signal(input_id, **words)
    return sim.run(1)



def skipping(sources, targets):
    """The counter's commit law advancing the units by two."""
    return lambda crank, units, tens: ((units + 2) % 10,
                                       (tens + (units >= 8)) % 10)


def restated(stop=324.0, law=advance):
    """The register counter, built here so that every variant has this
    module, one qualified name and one bank: only the units dial's stop
    or the commit law differs."""

    class Counter(AssemblyNode):
        crank = Driver(default=0, unit=Label('deg'))
        units = State(default=0, range=(0, 9), dtype=int)
        tens = State(default=0, range=(0, 9), dtype=int)

        units_dial = Dial(turn=Revolute(axis=(0, 0, 1),
                                        range=(0, stop)))
        tens_dial = Dial()

        (crank & units & tens).commits((units, tens), at=strokes, law=law)

        units.drives(units_dial.turn, ratio=DIGIT)
        tens.drives(tens_dial.turn, ratio=DIGIT)

    return Counter


class IdentityTest(BaseNodeTest):

    def test_the_identity_is_the_one_the_export_carries(self):
        out_dir = os.path.join(self.build_dir, 'machine_identity_export')
        export_node(built(Counter()), out_dir, widget=False)
        with open(os.path.join(out_dir, 'manifest.json')) as handle:
            manifest = json.load(handle)
        self.assertEqual(Sim(Counter()).identity,
                         manifest['machine']['identity'])

    def test_the_identity_does_not_move_with_the_bank(self):
        at_rest = Sim(Counter()).identity
        sim = Sim(Counter(), state={'units': 7})
        self.assertEqual(sim.identity, at_rest)
        saved = sim.snapshot()
        moved(sim, 'crank', by=1080.0)
        self.assertEqual(sim.state['tens'], 1)
        self.assertEqual(sim.identity, at_rest)
        sim.restore(saved)
        self.assertEqual(sim.identity, at_rest)
        sim.reset()
        self.assertEqual(sim.identity, at_rest)

    def test_different_machines_have_different_identities(self):
        self.assertNotEqual(Sim(Counter()).identity, Sim(Scaled()).identity)


class SnapshotIdentityTest(BaseNodeTest):
    """A snapshot carries the identity of the machine it was
    taken over, and restores into that machine only."""

    def taken(self):
        """Three strokes of the restated counter, and their snapshot."""
        sim = Sim(restated()())
        moved(sim, 'crank', by=1080.0)
        return sim, sim.snapshot()

    def assertRefused(self, model):
        source, saved = self.taken()
        target = Sim(model())
        # What makes this a test of the identity: the names agree, the
        # machines do not.
        self.assertEqual(target.snapshot().model, saved.model)
        self.assertNotEqual(target.identity, source.identity)
        before = target.state
        posed = target.node.units_dial.turn.value
        with self.assertRaises(ValueError) as caught:
            target.restore(saved)
        message = str(caught.exception)
        self.assertIn(source.identity, message)
        self.assertIn(target.identity, message)
        self.assertIn('Counter(crank,tens,units)', message)
        self.assertEqual(target.state, before)
        self.assertEqual(target.node.units_dial.turn.value, posed)

    def test_a_snapshot_carries_the_machines_identity(self):
        sim = Sim(Counter())
        moved(sim, 'crank', by=360.0)
        self.assertEqual(sim.snapshot().identity, sim.identity)
        self.assertEqual(sim.initial.identity, sim.identity)

    def test_the_listing_is_written_only_when_the_identity_is_asked(self):
        """Every law written out as text is most of what building a large
        machine costs, and working one asks for none of it."""
        with patch.object(Machine, 'described', autospec=True,
                          side_effect=Machine.described) as written:
            sim = Sim(Counter())
            sim.signal('crank', to=360.0, duration=1.0)
            sim.run(1.0)
            saved = sim.snapshot()
            sim.reset()
            sim.restore(saved)
            self.assertEqual(sim.snapshot(), saved)
            written.assert_not_called()
            self.assertEqual(sim.identity, Sim(Counter()).identity)
            self.assertEqual(saved.identity, sim.identity)
            self.assertEqual(written.call_count, 2)

    def test_a_snapshot_is_copied_and_kept_without_its_machine(self):
        sim = Sim(Counter())
        kept = pickle.loads(pickle.dumps(sim.snapshot()))
        self.assertEqual(kept, sim.snapshot())
        self.assertEqual(kept.identity, sim.identity)
        Sim(Counter()).restore(kept)

    def test_a_snapshot_restores_into_the_same_machine(self):
        _, saved = self.taken()
        target = Sim(restated()())
        target.restore(saved)
        self.assertEqual(target.state, saved.values)
        self.assertEqual(target.state['units'], 3)
        self.assertEqual(target.node.units_dial.turn.value, 108.0)

    def test_a_machine_whose_range_changed_refuses_the_snapshot(self):
        self.assertRefused(restated(stop=360.0))

    def test_a_machine_whose_commit_law_changed_refuses_the_snapshot(self):
        self.assertRefused(restated(law=skipping))


def motor(rate):
    """A switched motor at `rate` degrees a second, under one qualified
    name whatever its rate."""
    from .machine_project.motors import pressed, one_more

    class Motor(AssemblyNode):
        current = Driver(default=0.0, range=(0, 1))
        presses = State(default=0, dtype=int)

        shaft = Dial()

        current.drives(shaft.turn, rate=rate)
        (current & presses).commits(presses, at=pressed, law=one_more)

    return Motor


def train(high):
    """Two plays in a chain, the second's clearance above `high`, under
    one qualified name whatever its clearance."""
    from machinome.simulation import Play

    class Train(AssemblyNode):
        x = Driver(default=0.0)
        y = Dial()
        z = Dial()

        (x & y.turn).drives(y.turn, law=Play(low=-10.0, high=10.0))
        (y.turn & z.turn).drives(z.turn, law=Play(low=-10.0, high=high))

        def simulate(self):
            if self.y.turn.value is None:
                self.y.turn = 0.0
            if self.z.turn.value is None:
                self.z.turn = 0.0

    return Train


class DescribedTest(BaseNodeTest):
    """(4.2) What the identity is taken of names the clock, and every
    `rate=` and `Play` relation, so a bank taken against one machine is
    refused against a machine whose motor or whose play differs."""

    def lines(self, node_class, starting):
        return [line for line in Sim(node_class())._machine.described().splitlines()
                if line.startswith(starting)]

    def test_every_machine_lists_its_clock(self):
        self.assertEqual(self.lines(Counter, 'clock '), ['clock time'])
        self.assertEqual(self.lines(motor(6), 'clock '), ['clock time'])

    def test_a_rate_is_listed_with_its_ends_and_its_laws(self):
        from .machine_project.motors import MarbleCrank

        self.assertEqual(self.lines(motor(6), 'rate '),
                         ["rate ['current'] -> shaft.turn position None "
                          "| rate (6 * current)"])
        line, = self.lines(MarbleCrank, 'rate ')
        self.assertTrue(line.startswith(
            "rate ['angle', 'running'] -> crank.turn position angle "
            "| rate "), line)

    def test_a_play_is_listed_with_its_ends_and_its_offsets(self):
        self.assertEqual(self.lines(train(10.0), 'play '), [
            'play x -> y.turn low -10.0 high 10.0',
            'play y.turn -> z.turn low -10.0 high 10.0'])

    def test_a_changed_rate_changes_the_identity(self):
        self.assertNotEqual(Sim(motor(6)()).identity,
                            Sim(motor(7)()).identity)

    def test_a_changed_play_changes_the_identity(self):
        self.assertNotEqual(Sim(train(10.0)()).identity,
                            Sim(train(12.0)()).identity)

    def test_a_snapshot_of_another_rate_is_refused(self):
        source = Sim(motor(6)())
        source.signal('current', to=1.0)
        source.run(2)
        saved = source.snapshot()
        target = Sim(motor(7)())
        self.assertEqual(target.snapshot().model, saved.model)
        before = target.state
        with self.assertRaises(ValueError) as caught:
            target.restore(saved)
        self.assertIn(source.identity, str(caught.exception))
        self.assertEqual(target.state, before)

    def test_a_snapshot_of_another_play_is_refused(self):
        source = Sim(train(10.0)())
        source.signal('x', to=50.0)
        source.run(1)
        saved = source.snapshot()
        target = Sim(train(12.0)())
        self.assertEqual(target.snapshot().model, saved.model)
        with self.assertRaises(ValueError):
            target.restore(saved)
