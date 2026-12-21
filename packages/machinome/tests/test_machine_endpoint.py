# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Enigma I's measured release endpoint, through public declarations only,
and a surface reached exactly where a signal arrives or a run ends."""
import math
import unittest
from machinome.simulation import Sim

from .machine_project.endpoint import THRESHOLD, machine
from .machine_project.ties import NonStrict, Strict, T, UP


def signalled(sim, name='press', **words):
    """One signal on `name`, run for its one second."""
    sim.signal(name, **words)
    return sim.run(1)


def events(ran, name='press'):
    return [(c.signals[name], c.targets) for c in ran.commits]


def check_exact_endpoint_and_partition(form, direction):
    model = machine(form, direction=direction)
    threshold = -direction * THRESHOLD
    direct = Sim(model())
    uninterrupted = signalled(direct, to=0)
    assert direct.state['count'] == 1
    split = Sim(model())
    endpoint = signalled(split, to=threshold)
    assert split.state['press'] == threshold
    assert split.state['count'] == 1
    assert len(endpoint.commits) == 1
    assert endpoint.commits[0].signals['press'] == threshold
    assert signalled(split, to=threshold).commits == ()
    continuation = signalled(split, to=0)
    assert events(endpoint) + events(continuation) == events(uninterrupted)
    assert ({k: v for k, v in split.state.items() if k != 'time'}
            == {k: v for k, v in direct.state.items() if k != 'time'})


def check_strict_endpoint(direction):
    model = machine(strict=True, direction=direction)
    threshold = -direction * THRESHOLD
    sim = Sim(model())
    assert signalled(sim, to=threshold).commits == ()
    landing = math.nextafter(threshold, direction * math.inf)
    ran = signalled(sim, to=landing)
    assert [c.signals['press'] for c in ran.commits] == [landing]
    assert sim.state['count'] == 1
    assert signalled(sim, to=0).commits == ()


class EndpointTest(unittest.TestCase):
    def test_exact_endpoint_and_partition(self):
        for form in range(5):
            for direction in (-1, 1):
                with self.subTest(form=form, direction=direction):
                    check_exact_endpoint_and_partition(form, direction)

    def test_strict_endpoint(self):
        for direction in (-1, 1):
            with self.subTest(direction=direction):
                check_strict_endpoint(direction)

    def test_partition_bank_and_order_independently(self):
        direct, split = Sim(machine()()), Sim(machine()())
        uninterrupted = signalled(direct, to=0)
        endpoint = signalled(split, to=THRESHOLD)
        continuation = signalled(split, to=0)
        self.assertEqual(split.state, dict(direct.state, time=2.0))
        self.assertEqual(events(endpoint) + events(continuation),
                         events(uninterrupted))

    def test_reconstructable_endpoint_control(self):
        sim = Sim(machine()(), state={'press': 2 * THRESHOLD})
        ran = signalled(sim, to=THRESHOLD)
        self.assertEqual([c.signals['press'] for c in ran.commits],
                         [THRESHOLD])


class SignalTargetTest(unittest.TestCase):
    """A surface reached exactly where a signal arrives, inside a run:
    a strict one is left for the motion that carries past it, a
    non-strict one fires there."""

    def test_a_strict_surface_at_a_signals_target_waits(self):
        sim = Sim(Strict())
        sim.signal('crank', to=T, duration=0.5)
        ran = sim.run(1)
        self.assertEqual(ran.commits, ())
        self.assertEqual((sim.state['crank'], sim.state['a']), (T, 0))
        later = signalled(sim, 'crank', by=1.0)
        self.assertEqual(events(later, 'crank'), [(UP, {'a': 1})])
        self.assertEqual(signalled(sim, 'crank', by=1.0).commits, ())
        self.assertEqual(sim.state['a'], 1)

    def test_a_non_strict_surface_at_a_signals_target_fires_there(self):
        sim = Sim(NonStrict())
        sim.signal('crank', to=T, duration=0.5)
        ran = sim.run(1)
        self.assertEqual(events(ran, 'crank'), [(T, {'a': 1})])
        self.assertEqual(ran.commits[0].time, 0.5)
        self.assertEqual(signalled(sim, 'crank', by=1.0).commits, ())
        self.assertEqual(sim.state['a'], 1)


class RunEndTest(unittest.TestCase):
    """A surface reached exactly where a run ends, the signal still on
    its way: the crank signalled to `2 T` over two seconds stands at `T`
    after one."""

    def test_a_strict_surface_at_a_runs_end_fires_in_the_next_run(self):
        sim = Sim(Strict())
        sim.signal('crank', to=2 * T, duration=2)
        first = sim.run(1)
        self.assertEqual(first.commits, ())
        self.assertEqual(sim.state['crank'], T)
        second = sim.run(1)
        self.assertEqual(events(second, 'crank'), [(UP, {'a': 1})])
        self.assertGreater(second.commits[0].time, 1.0)
        self.assertEqual(sim.state['a'], 1)

    def test_a_non_strict_surface_at_a_runs_end_fires_there(self):
        sim = Sim(NonStrict())
        sim.signal('crank', to=2 * T, duration=2)
        first = sim.run(1)
        self.assertEqual(events(first, 'crank'), [(T, {'a': 1})])
        self.assertEqual(first.commits[0].time, 1.0)
        self.assertEqual(sim.run(1).commits, ())
        self.assertEqual(sim.state['a'], 1)
