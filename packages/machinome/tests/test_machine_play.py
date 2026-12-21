# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""`Play(low, high)` on the engine: a follower held between the instants
its source changes course.

`(source & follower).drives(follower, law=Play(low, high))` keeps
`source - follower` between `low` and `high`. Between two captures a
signal moves its input one way, so the follower stands at

    max(source - high, min(held, source - low))

`held` being where it stood when the signal on its source started; the
engine keeps `held` as memory of its own, captured wherever a signal on
the chain's input starts, is replaced, arrives or is halted. Where every
signal moves its input one way, every follower here stands where the
running engine puts it on the same machine, bit for bit, and so does
every signal's status.
"""

import random

from machinome.simulation import Sim
from machinome.simulation.clocked import Clocked, ClockedError

from .base import BaseNodeTest
from .clocked_project import plays
from .test_running_play import PlayTrain as RunningTrain
from .test_running_play_review import CONTACTS as RUNNING_CONTACTS
from .test_running_play_review import machine as running_pack
from .test_running_play_review import move as running_move

#: The wheel pack's coordinates, and the running fixture's names for them.
PACK = (('wheel3.turn', 'first.turn'), ('wheel2.turn', 'second.turn'),
        ('wheel1.turn', 'third.turn'), ('cam.turn', 'cam.turn'),
        ('pointer.turn', 'observer.turn'),
        ('independent.turn', 'independent.turn'))


def follower(held, source, low, high):
    """The play's follower, from where it was held and where its source
    stands."""
    return max(source - high, min(held, source - low))


def turns(sim, *names):
    """Each named part's turn, read from the part."""
    return [getattr(sim.node, name).turn.value for name in names]


def signal_to(sim, name, target, duration=1.0):
    """`name` signalled to `target` over `duration`, and the machine run
    for it: the run."""
    sim.signal(name, to=target, duration=duration)
    return sim.run(duration)


def entry(run, input_id):
    found = [one for one in run.signals if one.input == input_id]
    assert len(found) == 1, (input_id, run.signals)
    return found[0]


def pack_values(sim):
    values = dict(sim.state)
    for name, _running in PACK:
        part = name.split('.')[0]
        values[name] = getattr(sim.node, part).turn.value
    return values


class FollowerTest(BaseNodeTest):
    """The follower between captures, a flank and a reversal."""

    def test_the_follower_is_the_formula_of_its_source_and_held(self):
        sim = Sim(plays.PlayTrain())
        self.assertEqual(turns(sim, 'y', 'z'), [0.0, 0.0])
        sim.signal('x', by=100, duration=2)
        for step in range(1, 9):
            sim.run(0.25)
            x = sim.state['x']
            y = follower(0.0, x, -10.0, 10.0)
            z = follower(0.0, y, -10.0, 10.0)
            with self.subTest(time=sim.time):
                self.assertEqual(x, 100 * sim.time / 2)
                self.assertEqual(turns(sim, 'y', 'z'), [y, z])
        self.assertEqual(turns(sim, 'y', 'z'), [90.0, 80.0])

    def test_collected_at_a_flank_and_released_on_reversal(self):
        """The spec's pickup: `Play(low=-329, high=3)`, the source
        through 3 to 1590 and back to 1580, then on backward across the
        332 degrees of clearance."""
        sim = Sim(plays.Measured())
        signal_to(sim, 'dial', 3)
        self.assertEqual(turns(sim, 'wheel'), [0.0])
        signal_to(sim, 'dial', 1590)
        self.assertEqual(turns(sim, 'wheel'), [1587.0])
        sim.signal('dial', to=1580, duration=1)
        for _ in range(4):
            sim.run(0.25)
            with self.subTest(dial=sim.state['dial']):
                self.assertEqual(turns(sim, 'wheel'), [1587.0])
        # Backward across the clearance: still until the source stands
        # 329 behind, then carried at that offset.
        sim.signal('dial', to=1000, duration=58)
        for _ in range(58):
            sim.run(1)
            dial = sim.state['dial']
            with self.subTest(dial=dial):
                wheel, = turns(sim, 'wheel')
                if dial >= 1587 - 329:
                    self.assertEqual(wheel, 1587.0)
                else:
                    self.assertEqual(wheel, dial + 329)
        self.assertEqual(sim.state['dial'], 1000.0)
        self.assertEqual(turns(sim, 'wheel'), [1329.0])

    def test_a_reversal_sent_inside_a_run(self):
        """A signal sent at an instant inside one run replaces the one on
        its way there, and the follower is held where it was."""
        sim = Sim(plays.PlayTrain())
        sim.signal('x', to=100, duration=1)
        sim.at(1.0).signal('x', to=50, duration=1)
        sim.run(2)
        self.assertEqual(sim.state['x'], 50.0)
        self.assertEqual(turns(sim, 'y', 'z'), [60.0, 70.0])

    def test_split_signals_equal_one(self):
        whole = Sim(plays.wheel_pack())
        signal_to(whole, 'dial', 1440, duration=2)
        split = Sim(plays.wheel_pack())
        for target in (360, 720, 1080, 1440):
            signal_to(split, 'dial', target, duration=0.5)
        self.assertEqual(pack_values(split), pack_values(whole))
        self.assertEqual(split.snapshot().values, whole.snapshot().values)

    def test_a_snapshot_restored_and_replayed_gives_the_same_bank(self):
        sim = Sim(plays.wheel_pack())
        signal_to(sim, 'dial', 1590)
        sim.signal('dial', to=-700, duration=1)
        sim.run(0.3)
        saved = sim.snapshot()
        sim.run(0.7)
        completed = (sim.snapshot(), pack_values(sim))
        sim.restore(saved)
        sim.signal('dial', to=-700, duration=0.7)
        sim.run(0.7)
        self.assertEqual((sim.snapshot(), pack_values(sim)), completed)
        # A snapshot carries the memory into a new simulation too.
        other = Sim(plays.wheel_pack())
        other.restore(saved)
        other.signal('dial', to=-700, duration=0.7)
        other.run(0.7)
        self.assertEqual((other.snapshot(), pack_values(other)), completed)

    def test_the_memory_is_not_a_state(self):
        sim = Sim(plays.wheel_pack())
        signal_to(sim, 'dial', 1590)
        self.assertEqual(set(sim.state), {'button', 'dial', 'motor',
                                          'presses', 'time'})
        memory = set(sim.snapshot().values) - set(sim.state)
        self.assertEqual(len(memory), 3)
        self.assertEqual(sorted(sim.snapshot().values[name]
                                for name in memory),
                         sorted(turns(sim, 'wheel3', 'wheel2', 'wheel1')))
        with self.assertRaisesRegex(ValueError, 'names no declared'):
            Sim(plays.wheel_pack(), state={sorted(memory)[0]: 5.0})
        sim.reset()
        self.assertEqual(sim.snapshot(), sim.initial)
        self.assertEqual(turns(sim, 'wheel3', 'wheel2', 'wheel1'),
                         [0.0, 0.0, 0.0])

    def test_a_new_simulation_over_the_same_tree_starts_at_rest(self):
        node = plays.PlayTrain()
        first = Sim(node)
        signal_to(first, 'x', 100)
        self.assertEqual(turns(first, 'y', 'z'), [90.0, 80.0])
        second = Sim(node)
        self.assertEqual(second.snapshot().values,
                         Sim(plays.PlayTrain()).snapshot().values)
        self.assertEqual(turns(second, 'y', 'z'), [0.0, 0.0])

    def test_a_signal_of_zero_duration_on_a_source_is_refused(self):
        """`x` is read only through the plays, and the plays place `y`
        and `z`: a part's position reads it."""
        sim = Sim(plays.PlayTrain())
        before = sim.snapshot()
        with self.assertRaisesRegex(ValueError, "duration=0.*'y'.*'x'"):
            sim.signal('x', by=100, duration=0)
        self.assertEqual(sim.snapshot(), before)


class ChainTest(BaseNodeTest):
    """Plays in a chain, each output moving one way while its source
    does, against the running engine on the same machines."""

    def test_two_plays_as_the_running_engine(self):
        engine = Sim(plays.PlayTrain())
        running = Sim(RunningTrain(), 1.0)
        for by in (100.0, -5.0, -30.0, 47.5):
            engine.signal('x', by=by)
            engine.run(1)
            running.move('x', by=by, duration=1)
            running.run(1)
            with self.subTest(by=by):
                self.assertEqual(
                    [engine.state['x']] + turns(engine, 'y', 'z'),
                    [running.state[name]
                     for name in ('x', 'y.turn', 'z.turn')])
        self.assertEqual(turns(engine, 'y', 'z'), [102.5, 92.5])

    def test_the_wheel_pack_as_the_running_engine(self):
        """The review's seeded path over the vault's three wheels, each
        target one signal; the running fixture's contacts."""
        rng = random.Random(740370)
        path = [2, 360, 1590, 1580, 672, 720, 1182, 1140]
        path += [rng.uniform(-3000, 3000) for _ in range(32)]
        engine = Sim(plays.wheel_pack(RUNNING_CONTACTS))
        running = Sim(running_pack(), dt=1.0)
        for target in path:
            run = signal_to(engine, 'dial', target)
            command = running_move(running, target)
            self.assertEqual(entry(run, 'dial').status, command.status)
            values = pack_values(engine)
            with self.subTest(target=target):
                self.assertEqual(values['dial'], running.state['dial'])
                for name, running_name in PACK:
                    if name == 'pointer.turn':
                        continue
                    self.assertEqual(values[name],
                                     running.state[running_name], name)
                # The pointer is posed from the last wheel, where the
                # running engine adds up its increments tick by tick.
                self.assertEqual(values['pointer.turn'],
                                 -2 * values['wheel1.turn'])

    def test_large_travel_keeps_the_chain_on_its_landings(self):
        sim = Sim(plays.wheel_pack(((-329, 3),) * 3))
        for destination in (1e16, 0, -1e16, 0):
            previous = turns(sim, 'wheel3', 'wheel2', 'wheel1')
            signal_to(sim, 'dial', destination)
            source = sim.state['dial']
            with self.subTest(destination=destination):
                for wheel, held in zip(('wheel3', 'wheel2', 'wheel1'),
                                       previous):
                    wanted = follower(held, source, -329, 3)
                    self.assertEqual(turns(sim, wheel), [wanted])
                    source = wanted

    def test_a_large_offset_release_is_bit_identical(self):
        initial = 1e12
        sim = Sim(plays.wheel_pack(((-329, 3),) * 3, initial=initial))
        signal_to(sim, 'dial', initial + 1590)
        held = turns(sim, 'wheel3', 'wheel2', 'wheel1')
        signal_to(sim, 'dial', initial + 1580)
        self.assertEqual(turns(sim, 'wheel3', 'wheel2', 'wheel1'), held)


class StopTest(BaseNodeTest):
    """A stop reached through a play chain halts the signal on the
    chain's input, and only that one."""

    def test_a_downstream_stop_is_located_through_both_clearances(self):
        sim = Sim(plays.BoundedTrain())
        run = signal_to(sim, 'x', 100)
        self.assertEqual((entry(run, 'x').status, entry(run, 'x').admitted),
                         ('blocked', 40.0))
        self.assertEqual(sim.state['x'], 40.0)
        self.assertEqual(turns(sim, 'y', 'z'), [30.0, 20.0])
        self.assertEqual([(stop.coordinate, stop.side) for stop in run.stops],
                         [('z.turn', 'high')])

    def test_the_last_wheel_halts_the_dial_and_not_the_motor(self):
        sim = Sim(plays.wheel_pack(((-10, 10),) * 3, bounded=True))
        running = Sim(running_pack(((-10, 10),) * 3, bounded=True), dt=1.0)
        sim.signal('motor', by=7, duration=1)
        run = signal_to(sim, 'dial', 100)
        running.move('motor', by=7, duration=1)
        command = running_move(running, 100)
        self.assertEqual((entry(run, 'dial').status,
                          entry(run, 'motor').status),
                         ('blocked', 'completed'))
        self.assertEqual(entry(run, 'dial').admitted, 50.0)
        values = pack_values(sim)
        self.assertEqual(
            [values[name] for name in ('dial', 'wheel3.turn', 'wheel2.turn',
                                       'wheel1.turn', 'cam.turn',
                                       'pointer.turn', 'motor',
                                       'independent.turn')],
            [50.0, 40.0, 30.0, 20.0, 50.0, -40.0, 7.0, 7.0])
        self.assertEqual(entry(run, 'dial').admitted, command.admitted)
        for name, running_name in PACK:
            self.assertEqual(values[name], running.state[running_name], name)

        # At the stop, pushed again: blocked at once.
        again = signal_to(sim, 'dial', 100)
        self.assertEqual((entry(again, 'dial').status,
                          entry(again, 'dial').admitted), ('blocked', 0.0))
        # A released follower does not block its source.
        released = signal_to(sim, 'dial', -9)
        self.assertEqual(entry(released, 'dial').status, 'completed')
        self.assertEqual(released.stops, ())
        self.assertEqual(turns(sim, 'wheel1'), [20.0])
        # The other way, the stop at -20.
        back = signal_to(sim, 'dial', -100)
        self.assertEqual(entry(back, 'dial').status, 'blocked')
        self.assertEqual([sim.state['dial']] +
                         turns(sim, 'wheel3', 'wheel2', 'wheel1'),
                         [-50.0, -40.0, -30.0, -20.0])

    def test_a_wheel_at_its_stop_recollects_its_clearance(self):
        sim = Sim(plays.wheel_pack(((-10, 10),) * 3, bounded=True))
        signal_to(sim, 'dial', 100)
        signal_to(sim, 'dial', 40)
        self.assertEqual(turns(sim, 'wheel1'), [20.0])
        recollect = signal_to(sim, 'dial', 60)
        self.assertEqual((entry(recollect, 'dial').status,
                          entry(recollect, 'dial').admitted),
                         ('blocked', 10.0))
        self.assertEqual(sim.state['dial'], 50.0)

    def test_a_stop_on_a_part_after_the_chain(self):
        """The pointer, turned back twice the last wheel, ranged to 40
        degrees either way."""
        sim = Sim(plays.wheel_pack(((-10, 10),) * 3, pointer_bound=True))
        run = signal_to(sim, 'dial', 100)
        self.assertEqual(entry(run, 'dial').status, 'blocked')
        self.assertEqual([sim.state['dial']] + turns(sim, 'wheel1',
                                                     'pointer'),
                         [50.0, 20.0, -40.0])

    def test_a_refused_run_is_atomic(self):
        sim = Sim(plays.wheel_pack(((-10, 10),) * 3, bounded=True),
                  record=8)
        signal_to(sim, 'dial', 30)
        before = (sim.snapshot(), pack_values(sim), sim.commits, sim.stops)
        sim.signal('dial', to=100, duration=1)

        def refused(*args, **kwargs):
            raise RuntimeError('refused after the path was solved')

        judged = Clocked._judged
        Clocked._judged = refused
        try:
            with self.assertRaisesRegex(RuntimeError, 'refused after'):
                sim.run(1)
        finally:
            Clocked._judged = judged
        self.assertEqual((sim.snapshot(), pack_values(sim), sim.commits,
                          sim.stops), before)
        run = sim.run(1)
        self.assertEqual(entry(run, 'dial').status, 'blocked')
        self.assertEqual(turns(sim, 'wheel1'), [20.0])


class RefusalTest(BaseNodeTest):
    """What a play chain cannot be, refused where the machine is built."""

    def test_a_source_neither_a_driver_nor_a_plays_output(self):
        with self.assertRaisesRegex(
                ClockedError,
                r"\(middle\.turn, last\.turn\) drives last\.turn.*"
                r"'middle\.turn'.*neither a declared input nor"):
            Sim(plays.OrdinarySource())

    def test_one_source_two_plays(self):
        with self.assertRaisesRegex(
                ClockedError, r"'x' is the source of two plays.*a\.turn"
                r".*b\.turn"):
            Sim(plays.Branched())

    def test_two_plays_reading_each_other(self):
        with self.assertRaisesRegex(ClockedError,
                                    r"reaches '[ab]\.turn' from itself"):
            Sim(plays.Cycle())

    def test_a_follower_another_relation_drives(self):
        with self.assertRaisesRegex(
                ClockedError, r"wheel\.turn.*other drives wheel\.turn"):
            Sim(plays.Ambiguous())

    def test_a_follower_outside_its_interval_where_the_machine_starts(self):
        with self.assertRaisesRegex(
                ClockedError, r"x.*100\.0.*wheel\.turn.*0\.0.*"
                r"\[90\.0, 110\.0\]"):
            Sim(plays.InvalidRest())
        with self.assertRaisesRegex(ClockedError, r'\[90\.0, 110\.0\]'):
            Sim(plays.PlayTrain(), state={'x': 100.0})
