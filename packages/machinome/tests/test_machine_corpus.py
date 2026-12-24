# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The conformance corpus: what pins the two runtimes to each
other.

ADR-111's pattern, repeated for the executor.
`tests/machine-corpus.json` is written by
`tools/generate_machine_corpus.py` from the framework's OWN executor, so every expected value in it is a value the producer PRODUCED
and never one recomputed a second way -- which is what makes a
disagreement mean the consumer drifted. The framework replays it here;
the browser viewer replays the same file in `machinome-viewer` (cycle
5).

**Agreement is EXACT, bit for bit, floats included.** That is the one
substantive difference from the running corpus, which compares floats
within the run's own `1e-9`. The executor has no such window:
there is no `dt`, every event is SOLVED by division, and two relations
are ONE event exactly when their landings are the SAME float -- so a
consumer agreeing only within a tolerance would merge events this
framework keeps apart and split events it joins. JSON round-trips a
Python float exactly and a JavaScript double IS a Python float, so
exactness is reachable; the file carries `"tolerance": {"float": 0.0}`
so the claim is a field of the file and not a convention of its reader.
"""

import json
import math
import os
from unittest import TestCase

from machinome.simulation import Sim
from machinome.simulation.enumeration import bind_declared_defaults

from .base import BaseNodeTest
from .machine_project.stops import (BESIDE_TARGETS, LATE_RESTS, LATE_TARGETS,
                                    LEVER_REST, PLAY, SEAT, SHORT, SHORTER,
                                    SUMMED_TARGETS)

CORPUS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      'machine-corpus.json')

#: The machines whose signals are stopped at one instant.
AT_ONE_INSTANT = ('HalfwayLevers', 'TwinLevers', 'LateLevers', 'LeverAndFree',
                  'SummedLevers', 'LeadingLevers', 'RestingLevers',
                  'LiftBesideTwo', 'Latches')


def corpus():
    with open(CORPUS) as handle:
        return json.load(handle)


def machine_class(name):
    from tools.generate_machine_corpus import machine_class as found

    return found(name)


def _built(name):
    """One corpus machine, built at its declared defaults."""
    node = machine_class(name)()
    bind_declared_defaults(node)
    return node


class CorpusReplayTest(BaseNodeTest):
    """(9.6) The framework reproduces its own corpus, step by step, with
    NO tolerance anywhere in the comparison."""

    def setUp(self):
        super().setUp()
        self.corpus = corpus()

    def test_the_fixture_states_exactness_as_a_field_of_its_own(self):
        self.assertEqual(self.corpus['tolerance'], {'float': 0.0})
        self.assertEqual(self.corpus['generated_by'],
                         'tools/generate_machine_corpus.py')

    def replay(self, entry):
        node = machine_class(entry['name'])()
        bind_declared_defaults(node)
        sim = Sim(node)
        snapshots = {}
        self.assertEqual(len(entry['requests']), len(entry['script']),
                         entry['name'])
        for index, (step, expected) in enumerate(zip(entry['script'],
                                                     entry['requests'])):
            where = f'{entry["name"]} step {index} {step}'
            self.apply(sim, step, snapshots, expected, where)

    def apply(self, sim, step, snapshots, expected, where):
        if 'signal' in step or 'run' in step:
            # A signal naming an instruction is replayed as the name, so
            # a second runtime that agreed about the inputs and disagreed
            # about what a BUTTON does fails in the run that follows.
            if 'signal' in step:
                words = dict(step['signal'])
                name = words.pop('name')

                def made():
                    return sim.signal(name, **words)
            else:
                def made():
                    return sim.run(step['run'])

            before = sim.snapshot().values
            refused = expected.get('refused')
            if refused is not None:
                with self.assertRaises(Exception) as caught:
                    made()
                self.assertEqual(type(caught.exception).__name__,
                                 refused['kind'], where)
                for name in refused['names']:
                    self.assertIn(name, str(caught.exception), where)
                # A refused signal or run commits NOTHING: the bank after
                # it is the bank before it.
                self.assertEqual(sim.snapshot().values, before, where)
            else:
                result = made()
                if 'run' in step:
                    self.ran(result, expected, where)
        elif 'snapshot' in step:
            snapshots[step['snapshot']] = sim.snapshot()
        elif 'restore' in step:
            sim.restore(snapshots[step['restore']])
        elif 'reset' in step:
            sim.reset()
        else:
            self.fail(f'unknown script step {step!r}')
        # The whole bank, the memory the engine keeps for its motors and
        # its plays included: what a replay poses their parts from.
        bank = sim.snapshot().values
        self.assertEqual(sorted(bank), sorted(expected['bank']), where)
        for identifier, value in expected['bank'].items():
            self.exactly(bank[identifier], value, f'{where} {identifier}')

    def ran(self, result, expected, where):
        """What one run returned, against what the corpus recorded."""
        self.exactly(result.origin, expected['origin'], f'{where} origin')
        self.exactly(result.end, expected['end'], f'{where} end')
        self.assertEqual(len(result.commits), len(expected['commits']),
                         where)
        for found, want in zip(result.commits, expected['commits']):
            self.assertEqual(list(found.relations), want['relations'],
                             where)
            self.exactly(found.time, want['time'], f'{where} time')
            self.values(found.signals, want['signals'], f'{where} signals')
            self.values(found.targets, want['targets'], f'{where} targets')
        self.assertEqual(len(result.stops), len(expected['stops']), where)
        for found, want in zip(result.stops, expected['stops']):
            self.assertEqual(found.coordinate, want['coordinate'], where)
            self.assertEqual(found.side, want['side'], where)
            for name in ('bound', 'value', 'time'):
                self.exactly(getattr(found, name), want[name],
                             f'{where} stop {name}')
            self.values(found.signals, want['signals'],
                        f'{where} stop signals')
        self.assertEqual(len(result.signals), len(expected['signals']),
                         where)
        for found, want in zip(result.signals, expected['signals']):
            self.assertEqual((found.input, found.status),
                             (want['input'], want['status']), where)
            self.exactly(found.admitted, want['admitted'],
                         f'{where} admitted')

    def values(self, found, want, where):
        self.assertEqual(sorted(found), sorted(want), where)
        for identifier, value in want.items():
            self.exactly(found[identifier], value, f'{where} {identifier}')

    def exactly(self, found, want, where):
        """BIT FOR BIT, and not within a window: `assertEqual` on two
        doubles, with the integer/float distinction kept."""
        self.assertEqual(found, want, where)
        self.assertEqual(type(found), type(want), where)

    def test_the_framework_reproduces_its_own_corpus(self):
        for entry in self.corpus['machines']:
            with self.subTest(machine=entry['name']):
                self.replay(entry)

    def test_every_step_is_present_in_order(self):
        """Not a sample: every step the script named is recorded, in the
        order it was applied. A divergence that heals between two samples
        is a divergence."""
        for entry in self.corpus['machines']:
            with self.subTest(machine=entry['name']):
                self.assertEqual(len(entry['requests']),
                                 len(entry['script']))
                self.assertTrue(entry['script'])

    def test_one_representable_value_of_drift_fails_the_replay(self):
        """The exactness claim, PROVED rather than declared: a corpus
        whose recorded landing is moved by ONE representable value is
        rejected, where a `1e-9` window would have accepted it.

        This is the difference between the two corpora. A consumer
        within `1e-9` of a landing would merge events this framework
        keeps apart and split events it joins, and the `ties` fixtures
        are built on surfaces one representable value apart precisely so
        that difference is observable.
        """
        entry = json.loads(json.dumps(next(
            one for one in self.corpus['machines']
            if one['name'] == 'UlpPair')))
        step = next(one for one in entry['requests'] if one.get('commits'))
        landed = step['commits'][0]['signals']
        drifted = math.nextafter(landed['crank'], math.inf)
        self.assertNotEqual(drifted, landed['crank'])
        self.assertLess(abs(drifted - landed['crank']), 1e-9 * abs(drifted))
        landed['crank'] = drifted
        with self.assertRaises(AssertionError):
            self.replay(entry)


class CorpusDocumentTest(BaseNodeTest):
    """(9.6) The fixture carries the document it was run against, so it
    cannot drift from the producer it claims to come from."""

    def test_each_machines_real_document_reproduces_the_fixtures(self):
        from tools.generate_machine_corpus import DOCUMENT_KEYS, document_of

        for entry in corpus()['machines']:
            with self.subTest(machine=entry['name']):
                published = document_of(entry['name'])
                for key in DOCUMENT_KEYS:
                    self.assertEqual(published.get(key),
                                     entry['document'].get(key),
                                     f'{entry["name"]} {key}')

    def test_every_machine_publishes_the_one_form(self):
        """Every machine publishes version 18 with its `machine` object,
        its `rates` and its `plays`, and the tree its parts are placed
        by, without the paths and the mtimes a checkout decides."""
        for entry in corpus()['machines']:
            with self.subTest(machine=entry['name']):
                document = entry['document']
                self.assertEqual(document['version'], 18)
                self.assertEqual(document['machine']['clock'], 'time')
                self.assertIn('rates', document['machine'])
                self.assertIn('plays', document['machine'])
                self.assertLessEqual(set(document), {
                    'format', 'version', 'drivers', 'states',
                    'instructions', 'bindings', 'machine', 'places', 'root'})

                def walk(node):
                    self.assertNotIn('mtime', node)
                    self.assertNotIn('model', node)
                    self.assertIn('operations', node)
                    for child in node.get('children', ()):
                        walk(child)

                walk(document['root'])

    def test_a_runtime_finds_the_input_a_part_is_placed_from(self):
        """Teeth's zero-duration signal on the crank is refused naming
        the dial placed from it, and the dial's placement in the
        corpus's tree reads the crank."""
        from tools.generate_machine_corpus import free_names

        entry, = [one for one in corpus()['machines']
                  if one['name'] == 'Teeth']
        bindings = {binding['name']: binding['expression']
                    for binding in entry['document'].get('bindings', ())}
        dial, = [child for child in entry['document']['root']['children']
                 if child['name'] == 'crank_dial']
        read = set()
        for operation in dial['operations']:
            for value in ([operation[1]] if operation[0] == 'r'
                          else operation[1]):
                if not isinstance(value, (int, float)):
                    read |= free_names(value, bindings)
        self.assertIn('crank', read)
        self.assertIn('crank_dial', entry['requests'][4]['refused']['names'])

    def test_a_runtime_reads_off_the_tree_what_the_engine_does(self):
        """Which inputs a part's position reads, derived from the
        corpus's document alone -- every free name of a placement or a
        flexible part's shape, the bindings resolved, not descending into
        a binding a `rates` entry names as its `travel` -- is the set the
        engine refuses a zero-duration signal on, for every machine."""
        from machinome.core.expressions import parse
        from machinome.expression_graph import postorder
        from machinome.simulation.executor import _position_reads

        for entry in corpus()['machines']:
            with self.subTest(machine=entry['name']):
                document = entry['document']
                bindings = {binding['name']: binding['expression']
                            for binding in document.get('bindings', ())}
                travels = {rate['travel']
                           for rate in document['machine']['rates']}
                found = set()

                def read(value, seen):
                    if isinstance(value, (int, float)):
                        return
                    for item in postorder([parse(str(value))]):
                        if item.kind != 'name' or item.text in travels:
                            continue
                        if item.text in bindings:
                            if item.text not in seen:
                                seen.add(item.text)
                                read(bindings[item.text], seen)
                        else:
                            found.add(item.text)

                def walk(node):
                    for operation in node.get('operations', ()):
                        for value in ([operation[1]] if operation[0] == 'r'
                                      else operation[1]):
                            read(value, set())
                    for value in node.get('flexible', {}).get(
                            'params', {}).values():
                        read(value, set())
                    for child in node.get('children', ()):
                        walk(child)

                walk(document['root'])
                inputs = set(document['drivers'])
                node = _built(entry['name'])
                sim = Sim(node)
                self.assertEqual(found & inputs,
                                 set(_position_reads(node, sim._machine))
                                 & inputs)

    def test_the_corpus_holds_no_run_refused_at_a_judged_range(self):
        """A range the engine cannot follow is not published (design,
        "Open Questions", item 6), so a second runtime could not replay a
        run refused at one."""
        for entry in corpus()['machines']:
            node = _built(entry['name'])
            judged = {coordinate for coordinate, _why
                      in Sim(node)._machine.judged}
            for step in entry['requests']:
                refused = step.get('refused')
                if refused is None:
                    continue
                self.assertFalse(judged & set(refused['names']),
                                 (entry['name'], refused))

    def test_the_soroban_names_its_stop_by_the_parts_path(self):
        entry, = [one for one in corpus()['machines']
                  if one['name'] == 'Soroban']
        stops = [stop for step in entry['requests']
                 for stop in step.get('stops', ())]
        self.assertEqual([(stop['coordinate'], stop['side'])
                          for stop in stops],
                         [('Column 9.earth_beads-3.travel', 'high')])
        run = entry['requests'][-1]
        self.assertEqual({one['input']: one['status']
                          for one in run['signals']},
                         {'earth_2': 'completed', 'earth_9': 'blocked'})


class CoverageGuardTest(TestCase):
    """(9.7) The corpus's width is visible without running the
    generator: the guard is under direct test."""

    def test_the_committed_corpus_covers_every_stated_feature(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertEqual(uncovered_features(corpus()['machines']), [])

    def without(self, *names):
        return [entry for entry in corpus()['machines']
                if entry['name'] not in names]

    def test_a_corpus_with_no_conditional_is_refused(self):
        """`choose-by-a-condition`: the seat bench whose two bounds choose
        with `when` is the corpus's only conditional."""
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('a conditional in a planned law or bound',
                      uncovered_features(self.without('Bench')))

    def test_a_corpus_with_no_sign_event_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('sign', uncovered_features(self.without('Signed')))

    def test_a_corpus_with_no_ceil_event_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('ceil', uncovered_features(self.without('Ceiling')))

    def test_a_corpus_with_no_tie_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        missing = uncovered_features(
            self.without('SamePair', 'SwappedPair', 'Calculator'))
        self.assertIn('two relations landing on one float', missing)

    def test_a_corpus_with_no_ulp_apart_pair_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        # `Signed` states it too since closure 1 of
        # the machine's publication: a shuttle crossing its centre
        # takes TWO rising steps of `sign`, at 0.0 and at the float
        # above it, which are one representable value apart; and so do
        # `LandingOrder` and `HalfNut`, whose two landings are.
        self.assertIn('two surfaces one representable value apart',
                      uncovered_features(self.without('UlpPair', 'Signed',
                                                      'LandingOrder',
                                                      'HalfNut')))

    def test_a_corpus_with_no_strict_surface_reached_exactly_is_refused(self):
        """Closure 1(a): a request ending exactly on a STRICT surface
        fires nothing, and the request that begins there fires it one
        representable value along."""
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('a strict surface reached exactly',
                      uncovered_features(self.without('Strict')))

    def test_a_corpus_with_no_stop_from_zero_is_refused(self):
        """Closure 1(b): a bound stopping a coordinate that stands at
        exactly zero, whose own ulp is a denormal."""
        from tools.generate_machine_corpus import uncovered_features

        # The Curta-shaped `Calculator` states it too, at the selector
        # knob's own rest: a stop read from a coordinate standing at
        # zero is not rare, which is what made the defect worth
        # closing rather than deferring.
        self.assertIn('a stop from a coordinate at zero',
                      uncovered_features(
                          self.without('Standing', 'Calculator')))

    def test_a_corpus_with_no_clip_is_refused(self):
        """Every machine kept, but no signal halted at a bound: the
        corpus still states the ranges and loses the behaviour they are
        for."""
        from tools.generate_machine_corpus import uncovered_features

        machines = []
        for entry in corpus()['machines']:
            copy = dict(entry)
            copy['requests'] = [dict(step, stops=[]) if 'stops' in step
                                else step for step in entry['requests']]
            machines.append(copy)
        missing = uncovered_features(machines)
        self.assertIn('a signal halted at a numeric bound', missing)
        self.assertIn('a signal halted at a bound stated as an expression',
                      missing)
        self.assertIn('a constraint level partitioned at its own jump '
                      'surfaces', missing)

    def test_a_corpus_with_no_zero_travel_admission_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        def travelled(step):
            if 'signals' not in step:
                return step
            return dict(step, signals=[
                dict(one, admitted=1.0) if one['admitted'] == 0.0 else one
                for one in step['signals']])

        machines = []
        for entry in corpus()['machines']:
            copy = dict(entry)
            copy['requests'] = [travelled(step) for step in entry['requests']]
            machines.append(copy)
        missing = uncovered_features(machines)
        self.assertIn('a signal halted at zero travel', missing)
        self.assertNotIn('a signal halted at a numeric bound', missing)

    def test_a_corpus_with_no_conflict_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('two relations writing one state at one landing',
                      uncovered_features(self.without('Conflict')))

    def test_a_corpus_with_no_exact_half_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('an integer state whose law lands exactly halfway',
                      uncovered_features(self.without('Calculator')))

    def test_a_corpus_with_no_port_chain_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('a chain composed through an intermediate port',
                      uncovered_features(self.without('Calculator')))

    def test_a_corpus_with_no_negative_remainder_is_refused(self):
        """Every machine kept, but no bank carrying a negative value:
        the corpus still states the `%` law and loses the operand that
        makes the published remainder a question."""
        from tools.generate_machine_corpus import uncovered_features

        machines = []
        for entry in corpus()['machines']:
            copy = dict(entry)
            copy['requests'] = [
                dict(step, bank={name: abs(value) for name, value
                                 in step['bank'].items()})
                for step in entry['requests']]
            machines.append(copy)
        self.assertIn('a commit law taking a remainder of a negative '
                      'operand', uncovered_features(machines))

    def test_a_corpus_with_no_clock_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        # Every machine banks its clock, and an event is located on it
        # wherever its level reads a part a motor moves.
        missing = uncovered_features(self.without(
            'Regulator', 'Lift', 'ClockAlone', 'Joint', 'Bilinear', 'Cubic',
            'FastMotor', 'ReversibleEngine', 'MarbleCrank', 'OneTurnClutch',
            'HalfNut', 'GearTrain'))
        self.assertIn('an event located on the clock', missing)
        self.assertIn('a run refused for running backwards', missing)
        nothing = uncovered_features([])
        self.assertIn('a banked clock', nothing)
        self.assertIn('a run on the clock no bound halts', nothing)

    def test_a_corpus_with_no_bank_returning_from_outside_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        self.assertIn('a bank standing outside a bound and moving back '
                      'inside it', uncovered_features(self.without(
                          'Standing')))


class SignalInventoryTest(TestCase):
    """The corpus of signals and runs: a corpus missing any of what the
    one engine adds to the executor is refused, each feature with the
    machines that carry it removed."""

    def missing(self, *names):
        from tools.generate_machine_corpus import uncovered_features

        return uncovered_features([entry for entry in corpus()['machines']
                                   if entry['name'] not in names])

    def test_two_signals_moving_together(self):
        self.assertIn('two signals moving together',
                      self.missing('Joint', 'Stroke', 'Product', 'Soroban',
                                   'LiftedLever', 'SeatedByTwo',
                                   'SummedSlide', 'LimitedByTwo',
                                   'LimitedByProduct', 'Carriage',
                                   'TurnedBack', *AT_ONE_INSTANT))

    def test_an_event_landed_in_the_clock(self):
        self.assertIn('an event landed in the clock',
                      self.missing('Joint', 'Bilinear', 'Cubic',
                                   'ReversibleEngine', 'MarbleCrank',
                                   'HalfNut', 'Carriage', 'GearTrain'))

    def test_two_events_of_different_names_at_one_place(self):
        self.assertIn('an event landed in the clock at the place of one '
                      'landed in an input', self.missing('HalfNut'))

    def test_a_halt_of_one_of_two_signals(self):
        self.assertIn('a halt of one of two signals',
                      self.missing('Stroke', 'Soroban', 'LeverAndFree',
                                   'Latches'))

    def test_a_replacement(self):
        # The counter's signal of zero duration replaces the one its
        # refused run left on its way.
        self.assertIn('a signal replaced on its way',
                      self.missing('Joint', 'Counter'))

    def test_the_two_corrected_cases(self):
        self.assertIn('an event one representable value past where its run '
                      'resumed', self.missing('Teeth'))
        self.assertIn('two events in landing order against their solved '
                      'fractions', self.missing('LandingOrder'))

    def test_a_refused_signal(self):
        self.assertIn('a refused signal', self.missing('Counter'))

    def test_a_zero_duration_signal_admitted_and_refused(self):
        self.assertIn('a zero-duration signal admitted',
                      self.missing('Counter', 'SwitchMotor',
                                   'ReversibleEngine', 'MarbleCrank',
                                   'Latches', 'Geared'))
        self.assertIn('a zero-duration signal refused', self.missing('Teeth'))

    def test_a_run_of_zero_seconds(self):
        self.assertIn('a run of zero seconds',
                      self.missing('Joint', 'Counter', 'Regulator',
                                   'SwitchMotor'))

    def test_a_level_of_degree_two(self):
        self.assertIn('a level of degree two',
                      self.missing('Bilinear', 'Product', 'Cubic',
                                   'ReversibleEngine', 'LimitedByProduct',
                                   'GearTrain'))

    def test_a_level_of_degree_three_refused(self):
        self.assertIn('a level of degree three refused when signalled',
                      self.missing('Cubic'))


class MemoryInventoryTest(TestCase):
    """The corpus of the memory the engine keeps: a corpus missing a
    motor nothing reads, a motor an event reads, a rate gliding through
    zero, a position and a rate on one relation, a motor standing still
    again, one standing still beside one that turns, one an event stops,
    or a chain of plays is refused, each with the machines that carry it
    removed."""

    def missing(self, *names):
        from tools.generate_machine_corpus import uncovered_features

        return uncovered_features([entry for entry in corpus()['machines']
                                   if entry['name'] not in names])

    def test_a_motor_nothing_reads(self):
        self.assertIn('a motor nothing reads',
                      self.missing('SwitchMotor', 'Flywheel', 'TwoMotors',
                                   'TurnedBack'))

    def test_a_motor_an_event_reads(self):
        self.assertIn('a motor an event reads',
                      self.missing('FastMotor', 'ReversibleEngine',
                                   'MarbleCrank', 'Regulator', 'Lift',
                                   'ClockAlone', 'Joint', 'Bilinear',
                                   'Cubic', 'OneTurnClutch', 'HalfNut',
                                   'GearTrain'))

    def test_a_motor_standing_still_again(self):
        self.assertIn('a motor standing still again where it stopped',
                      self.missing('Flywheel', 'TwoMotors', 'OneTurnClutch'))

    def test_a_motor_standing_still_beside_one_that_turns(self):
        self.assertIn('a motor standing still beside one that turns',
                      self.missing('TwoMotors'))

    def test_a_motor_an_event_stops(self):
        self.assertIn('a motor an event stops',
                      self.missing('OneTurnClutch', 'HalfNut'))

    def test_a_motor_that_stands_still_keeps_every_digit(self):
        """Once its rate is nothing, every step until it turns again
        records the same memory, however much time passes."""
        found = {entry['name']: entry for entry in corpus()['machines']}
        # The step the wheel is stopped in, and the last before it is
        # given a speed again.
        for name, stopped, last in (('Flywheel', 6, 9),
                                    ('OneTurnClutch', 4, 8)):
            with self.subTest(machine=name):
                kept = [{key: value for key, value in step['bank'].items()
                         if key.startswith('_rate0_')}
                        for step in found[name]['requests'][stopped:last + 1]]
                self.assertNotEqual(kept[0]['_rate0_carried'], 0.0)
                self.assertEqual(kept[0]['_rate0_rate'], 0.0)
                self.assertEqual(kept, [kept[0]] * len(kept))

    def test_a_rate_gliding_through_zero(self):
        self.assertIn('a rate gliding through zero',
                      self.missing('ReversibleEngine', 'TurnedBack'))

    def test_a_position_and_a_rate_on_one_relation(self):
        self.assertIn('a position and a rate on one relation',
                      self.missing('MarbleCrank', 'TurnedBack'))

    def test_a_stop_on_a_repeated_part(self):
        self.assertIn('a signal halted at a stop on a repeated part',
                      self.missing('Soroban'))

    def test_a_chain_of_plays(self):
        self.assertIn('a chain of plays', self.missing('BoundedTrain'))

    def test_a_stop_through_a_chain_of_plays(self):
        self.assertIn('a signal halted through a chain of plays',
                      self.missing('BoundedTrain'))

    def test_a_bank_carries_the_memory(self):
        """A recorded bank is the whole bank a snapshot carries, the
        memory included, so a replay can pose a motor's part and a
        play's follower from it."""
        found = {entry['name']: entry for entry in corpus()['machines']}
        for name in ('SwitchMotor', 'BoundedTrain'):
            with self.subTest(machine=name):
                entry = found[name]
                declared = (set(entry['document']['drivers'])
                            | set(entry['document']['states']) | {'time'})
                memory = set(entry['requests'][-1]['bank']) - declared
                self.assertTrue(memory)
                self.assertGreater(len({
                    tuple(step['bank'][key] for key in sorted(memory))
                    for step in entry['requests']}), 1)


class RoundedStopTest(TestCase):
    """The stops a rounding would lose: a corpus missing a stop a
    rounding short of where its signal is sent or of the instant two
    signals end, or a bound flat at its limit up to a kink that is solved
    a rounding past it, for one signal or for two, is refused, each with
    the machines that carry it removed; and each is recorded where a hand
    works it out to be."""

    def missing(self, *names):
        from tools.generate_machine_corpus import uncovered_features

        return uncovered_features([entry for entry in corpus()['machines']
                                   if entry['name'] not in names])

    def runs(self, name):
        """What each run of one machine's script returned."""
        entry, = [one for one in corpus()['machines'] if one['name'] == name]
        return [recorded for step, recorded
                in zip(entry['script'], entry['requests']) if 'run' in step]

    def statuses(self, run):
        return {one['input']: one['status'] for one in run['signals']}

    def test_a_stop_a_rounding_short_of_where_its_signal_is_sent(self):
        self.assertIn('a stop a rounding short of where its signal is sent',
                      self.missing('LiftedLever', 'PairedLevers',
                                   'TwinLevers', 'LateLevers',
                                   'LiftBesideTwo'))

    def test_a_bound_flat_at_its_limit_up_to_a_kink(self):
        self.assertIn('a bound flat up to a kink solved past it',
                      self.missing('Seated'))

    def test_two_signals_moving_a_bound_flat_at_its_limit(self):
        self.assertIn('two signals moving a bound flat up to a kink solved '
                      'past it', self.missing('SeatedByTwo'))

    def test_a_stop_a_rounding_short_of_the_instant_two_signals_end(self):
        self.assertIn('a stop a rounding short of the instant two signals '
                      'end', self.missing('SummedSlide', 'SeatedByTwo',
                                          'LiftBesideTwo'))

    def test_the_lever_is_stopped_at_its_bound(self):
        """Alone, and with a plate whose stop breaks its path: the
        lever's stop is then at the run's end and not past it."""
        alone, beside = self.runs('LiftedLever')
        self.assertEqual([(stop['coordinate'], stop['bound'], stop['signals'],
                           stop['time']) for stop in alone['stops']],
                         [('slide.travel', SHORT, {'height': SHORT}, 1.0)])
        self.assertEqual(alone['signals'],
                         [{'input': 'height', 'admitted': SHORT - LEVER_REST,
                           'status': 'blocked'}])
        self.assertEqual([(stop['coordinate'], stop['time'])
                          for stop in beside['stops']],
                         [('plate.lift', 1.3 * (9.0 / 39.2)),
                          ('slide.travel', 1.3)])
        self.assertEqual((beside['end'], beside['bank']['time'],
                          beside['bank']['height']), (1.3, 1.3, SHORT))

    def test_the_nearer_of_two_levers_stops_the_signal(self):
        run, = self.runs('PairedLevers')
        self.assertEqual([(stop['coordinate'], stop['bound'])
                          for stop in run['stops']],
                         [('back.travel', SHORTER)])
        self.assertEqual(run['bank']['height'], SHORTER)

    def test_the_ring_is_stopped_at_the_end_of_its_play(self):
        self.assertEqual([(self.statuses(run), run['bank']['ring'],
                           [stop['bound'] for stop in run['stops']])
                          for run in self.runs('Seated')],
                         [({'ring': 'blocked'}, PLAY, [SEAT]),
                          ({'ring': 'blocked'}, -PLAY, [SEAT])])

    def test_two_signals_are_stopped_at_the_end_of_the_play(self):
        """Two of a sign, two against each other, and, from within the
        play, a path that ends at the first number past it: where the two
        stand adds to the play, or to the numbers just short of it that
        the last instant inside the play gives."""
        first, against, within, past = self.runs('SeatedByTwo')
        self.assertEqual(self.statuses(within),
                         {'ring': 'completed', 'sleeve': 'completed'})
        for run, way in ((first, 1.0), (against, -1.0), (past, 1.0)):
            with self.subTest(origin=run['origin'], way=way):
                self.assertEqual(self.statuses(run),
                                 {'ring': 'blocked', 'sleeve': 'blocked'})
                turn = way * (run['bank']['ring'] + run['bank']['sleeve'])
                self.assertLessEqual(turn, PLAY)
                self.assertGreater(turn, PLAY - 4 * math.ulp(PLAY))
        self.assertEqual(past['stops'][0]['time'],
                         math.nextafter(past['end'], 0.0))

    def test_two_signals_are_stopped_an_instant_before_their_end(self):
        _still, run = self.runs('SummedSlide')
        self.assertEqual(self.statuses(run),
                         {'ring': 'blocked', 'sleeve': 'blocked'})
        stop, = run['stops']
        self.assertEqual(stop['time'], math.nextafter(run['end'], 0.0))
        self.assertEqual((stop['time'] - run['origin'])
                         / (run['end'] - run['origin']), 1.0)
        self.assertEqual(stop['bound'],
                         math.nextafter(sum(SUMMED_TARGETS), -math.inf))
        self.assertLessEqual(stop['value'], stop['bound'])


class OneInstantTest(TestCase):
    """Several inputs stopped at one instant, each by a bound of its own:
    a corpus is refused without a machine that an engine halting every
    input at the fraction of the path its first stop is would answer
    otherwise, each way it would, and each is recorded where a hand works
    it out to be."""

    missing = RoundedStopTest.missing
    runs = RoundedStopTest.runs
    statuses = RoundedStopTest.statuses

    def last(self, name):
        """The last run of one machine's script, and its stops as
        `{coordinate: (bound, value, signals)}`."""
        run = self.runs(name)[-1]
        return run, {stop['coordinate']: (stop['bound'], stop['value'],
                                          stop['signals'])
                     for stop in run['stops']}

    def test_an_input_carried_past_its_own_bound(self):
        self.assertIn('an input another stop would carry past its own bound',
                      self.missing('HalfwayLevers', 'TwinLevers',
                                   'SummedLevers', 'LeadingLevers',
                                   'RestingLevers', 'LiftBesideTwo'))

    def test_an_input_left_short_of_its_own_bound(self):
        self.assertIn('an input another stop would leave short of its own as '
                      'the run ends', self.missing('LateLevers'))

    def test_a_signal_left_short_of_its_target(self):
        self.assertIn('a signal another stop would leave short of its target '
                      'as the run ends', self.missing('LeverAndFree'))

    def test_a_level_two_signals_move(self):
        self.assertIn('a level two signals move exceeded where another stop '
                      'halts them',
                      self.missing('SummedLevers', 'LeadingLevers',
                                   'RestingLevers', 'LiftBesideTwo'))

    def test_two_signals_of_zero_duration(self):
        self.assertIn('two signals of zero duration each stopped by a bound '
                      'of its own', self.missing('Latches'))

    def test_each_of_two_levers_is_stopped_at_its_own_bound(self):
        """Half way, at the end of a path from the clock's zero, and at
        the end of one from 2.5 s."""
        for name, ring, sleeve, time in (
                ('HalfwayLevers', 2.85, 3.1999999999999997, 0.5),
                ('TwinLevers', SHORT, SHORT, 1.0),
                ('LateLevers', *[math.nextafter(to, -math.inf)
                                 for to in LATE_TARGETS], 4.0)):
            with self.subTest(machine=name):
                run, stops = self.last(name)
                self.assertEqual(self.statuses(run),
                                 {'ring': 'blocked', 'sleeve': 'blocked'})
                self.assertEqual(stops, {
                    'one.travel': (ring, ring, {'ring': ring}),
                    'two.travel': (sleeve, sleeve, {'sleeve': sleeve})})
                self.assertEqual({stop['time'] for stop in run['stops']},
                                 {time})
                self.assertEqual((run['bank']['ring'], run['bank']['sleeve']),
                                 (ring, sleeve))

    def test_a_free_lever_arrives_as_the_other_is_stopped(self):
        run, stops = self.last('LeverAndFree')
        self.assertEqual(self.statuses(run),
                         {'ring': 'blocked', 'sleeve': 'completed'})
        self.assertEqual(list(stops), ['one.travel'])
        self.assertEqual(run['bank']['sleeve'], LATE_TARGETS[1])
        self.assertEqual({one['input']: one['admitted']
                          for one in run['signals']}['sleeve'],
                         LATE_TARGETS[1] - LATE_RESTS[1])

    def test_a_ring_and_the_sleeve_that_shares_its_second_slide(self):
        """Both blocked inside both bounds: the ring at its own, or, where
        the ring itself leads too far, a rounding short of it."""
        for name, own, limit, turn in (
                ('SummedLevers', 2.5, 1.6500000000000001, (1.0, 1.0)),
                ('LeadingLevers', 2.45, 1.3499999999999999, (1.0, -1.0)),
                ('RestingLevers', -0.3, 0.0, (-1.0, 1.0))):
            with self.subTest(machine=name):
                run, stops = self.last(name)
                self.assertEqual(self.statuses(run),
                                 {'ring': 'blocked', 'sleeve': 'blocked'})
                ring, sleeve = run['bank']['ring'], run['bank']['sleeve']
                placed = turn[0] * ring + turn[1] * sleeve
                self.assertLessEqual(ring, own)
                self.assertGreater(ring, own - 4 * math.ulp(own))
                self.assertLessEqual(placed, limit)
                self.assertGreater(placed, limit - 1e-14)
                self.assertIn('two.travel', stops)

    def test_a_slide_beside_one_two_others_move(self):
        run, stops = self.last('LiftBesideTwo')
        self.assertEqual(self.statuses(run),
                         dict.fromkeys(('lift', 'ring', 'sleeve'), 'blocked'))
        own = math.nextafter(BESIDE_TARGETS[0], -math.inf)
        self.assertEqual(stops['one.travel'], (own, own, {'lift': own}))
        bound, value, signals = stops['two.travel']
        self.assertEqual(sorted(signals), ['ring', 'sleeve'])
        self.assertEqual(bound, math.nextafter(sum(BESIDE_TARGETS[1:]),
                                               -math.inf))
        self.assertLessEqual(value, bound)

    def test_a_latch_goes_to_its_own_stop_or_to_its_target(self):
        first, second = self.runs('Latches')
        for run, statuses, places in (
                (first, ('blocked', 'blocked'), (2.0, 2.0)),
                (second, ('completed', 'blocked'), (1.0, 2.0))):
            with self.subTest(places=places):
                self.assertEqual(self.statuses(run),
                                 dict(zip(('left', 'right'), statuses)))
                self.assertEqual((run['bank']['left'], run['bank']['right']),
                                 places)
                self.assertEqual({stop['time'] for stop in run['stops']},
                                 {run['origin']})


class OnTheSpotTest(TestCase):
    """A limit that comes to stand exactly where the part is, read past at
    the jump a piece of the path is cut at: a corpus missing it, for one
    signal or two, or a stop beyond one, is refused; and each machine
    records what a hand works it out to do."""

    def missing(self, *names):
        from tools.generate_machine_corpus import uncovered_features

        return uncovered_features([entry for entry in corpus()['machines']
                                   if entry['name'] not in names])

    def runs(self, name):
        entry, = [one for one in corpus()['machines'] if one['name'] == name]
        return [recorded for step, recorded
                in zip(entry['script'], entry['requests']) if 'run' in step]

    def test_a_corpus_without_it_is_refused(self):
        self.assertIn('a limit on the spot read past at its jump',
                      self.missing('OnTheSpot'))
        self.assertIn('two signals moving a limit on the spot read past at '
                      'its jump',
                      self.missing('LimitedByTwo', 'LimitedByProduct'))
        self.assertIn('a stop beyond a limit on the spot read past at its '
                      'jump', self.missing('Gated'))

    def test_no_signal_is_stopped_at_it(self):
        for name, places in (
                ('OnTheSpot', [{'choice': 1.27}, {'choice': 2.9},
                               {'choice': 0.3},
                               {'choice': 0.9999999999999999},
                               {'choice': 2.0}]),
                ('LimitedByTwo', [{'choice': 1.1, 'second': 0.6}]),
                ('LimitedByProduct', [{'choice': 1.9, 'second': 8.0}])):
            for run, place in zip(self.runs(name), places, strict=True):
                with self.subTest(machine=name, place=place):
                    self.assertEqual(run['stops'], [])
                    self.assertEqual({one: run['bank'][one] for one in place},
                                     place)
                    self.assertNotIn('blocked', [one['status'] for one
                                                 in run['signals']])

    def test_the_gate_beyond_it_stops_the_signal(self):
        run, = self.runs('Gated')
        self.assertEqual([one['status'] for one in run['signals']],
                         ['blocked'])
        stop, = run['stops']
        self.assertEqual(stop['signals'], {'choice': math.nextafter(2.2, 0)})


class NonFiniteGuardTest(TestCase):
    """Follow-up of 2026-09-17: no corpus machine records a value that is
    not a finite number."""

    def test_the_committed_corpus_records_only_finite_values(self):
        from tools.generate_machine_corpus import non_finite_records

        self.assertEqual(non_finite_records(corpus()['machines']), [])

    def test_a_machine_banking_an_infinity_is_refused(self):
        """The fixture is not edited on disk: one committed machine is
        doctored in memory, exactly as the exactness guard's cases
        are."""
        from tools.generate_machine_corpus import non_finite_records

        entry = dict(next(one for one in corpus()['machines']
                          if one['name'] == 'Counter'))
        requests = json.loads(json.dumps(entry['requests']))
        banked = sorted(requests[0]['bank'])[0]
        requests[0]['bank'][banked] = float('inf')
        entry['requests'] = requests
        self.assertEqual(non_finite_records([entry]),
                         [('Counter', 0, f'the step.bank.{banked}')])


class ExactnessGuardTest(TestCase):
    """(9.8) A machine whose published machinery is not exactly
    reproducible is refused, naming the operation the claim does not
    cover."""

    def test_the_committed_corpus_carries_no_inexact_operation(self):
        from tools.generate_machine_corpus import inexact_operations

        self.assertEqual(inexact_operations(corpus()['machines']), [])

    def doctored(self, where, expression):
        """One committed machine with one published expression replaced
        -- the fixture is not edited on disk, and the guard reads the
        fixture."""
        entry = dict(next(one for one in corpus()['machines']
                          if one['name'] == 'Counter'))
        document = json.loads(json.dumps(entry['document']))
        if where == 'law':
            document['machine']['commits'][0]['law'][0] = expression
        else:
            document['machine']['commits'][0]['at']['level'] = expression
        entry['document'] = document
        return [entry]

    def test_a_trigonometric_commit_law_is_refused(self):
        from tools.generate_machine_corpus import inexact_operations

        found = inexact_operations(self.doctored('law', 'sin(units)'))
        self.assertEqual(found, [('Counter', 'a commit law', 'sin')])

    def test_a_trigonometric_event_level_is_refused(self):
        from tools.generate_machine_corpus import inexact_operations

        found = inexact_operations(self.doctored('level', 'cos(crank)'))
        self.assertEqual(found, [('Counter', 'an event level', 'cos')])

    def test_a_power_is_refused(self):
        from tools.generate_machine_corpus import inexact_operations

        found = inexact_operations(self.doctored('law', '(units ^ 2)'))
        self.assertEqual(found, [('Counter', 'a commit law', '^')])

    def test_a_square_root_is_admitted(self):
        """IEEE requires `sqrt` correctly rounded, so one double in
        gives one double out in either runtime."""
        from tools.generate_machine_corpus import inexact_operations

        self.assertEqual(inexact_operations(
            self.doctored('law', 'sqrt(units)')), [])

    def test_what_pins_the_documents_own_remainder_is_not_the_parity_fixture(
            self):
        """Task 9.8 asks what ADR-022's parity fixture already pins for
        the document's own `%`. RECORDED, and it is not what this
        cycle's design assumed: the fixture pins the symbolic VOCABULARY
        -- every name `machinome.math` may emit, function for function
        across the runtimes -- and `%` is an OPERATOR, not one of those
        names, so no case of it carries a remainder at all.

        This corpus pins the DESUGARED form a commit law carries,
        exactly, and its `bindings` tables carry the remainder as well;
        neither is pinned by the parity fixture (evidence.md, "What the
        parity fixture pins").
        """
        from machinome import math as sn_math
        from machinome.expression_graph import GraphValue, as_node
        from tools.generate_parity_fixture import vocabulary_cases

        cases, _table = vocabulary_cases()
        self.assertNotIn('%', sn_math.SYMBOLIC_BUILTINS)
        written = [str(GraphValue(as_node(case['expression'])))
                   for case in cases]
        self.assertTrue(written)
        self.assertFalse([one for one in written if '%' in one])
        remainders = [entry['expression']
                      for machine in corpus()['machines']
                      for entry in machine['document'].get('bindings', ())
                      if '%' in entry['expression']]
        self.assertTrue(remainders)


class TriggeredStepTest(BaseNodeTest):
    """The corpus records what a BUTTON does.

    If the corpus recorded only signals on inputs, the two runtimes could
    agree about them and disagree about what an instruction means. A
    signal naming an instruction is therefore recorded as its name and
    the run after it is recorded in full, so a divergence in the
    instruction's meaning is a replay failure like any other.
    """

    def steps(self):
        """Every `(machine, script step, recorded step)` the corpus
        carries, so a named signal can be found without knowing where it
        was put."""
        for entry in corpus()['machines']:
            for step, recorded in zip(entry['script'], entry['requests']):
                yield entry, step, recorded

    def test_the_corpus_plays_an_instruction_in_each_form(self):
        found = {'by': [], 'targets': []}
        for entry, step, _recorded in self.steps():
            name = (step.get('signal') or {}).get('name')
            declared = entry['document']['instructions'].get(name)
            if declared is None:
                continue
            for form in found:
                if form in declared:
                    found[form].append((entry['name'], name))
        self.assertTrue(found['by'], 'no instruction signalled BY a travel')
        self.assertTrue(found['targets'],
                        'no instruction signalled TO a target')

    def test_a_recorded_run_carries_what_it_returned(self):
        for entry, step, recorded in self.steps():
            if 'run' not in step or 'refused' in recorded:
                continue
            with self.subTest(machine=entry['name'], step=step):
                for key in ('bank', 'origin', 'end', 'commits', 'stops',
                            'signals'):
                    self.assertIn(key, recorded)

    def test_every_recorded_run_carries_both_its_instants(self):
        """The two instants are recorded on every run, and every event
        and stop lies between them."""
        for entry, step, recorded in self.steps():
            if 'run' not in step or 'refused' in recorded:
                continue
            with self.subTest(machine=entry['name'], step=step):
                self.assertEqual(recorded['end'] - recorded['origin'],
                                 step['run'])
                for one in recorded['commits'] + recorded['stops']:
                    self.assertGreaterEqual(one['time'], recorded['origin'])
                    self.assertLessEqual(one['time'], recorded['end'])

    def test_a_triggered_step_equals_the_same_request_made_by_hand(self):
        """The `Calculator` script signals `Stroke`, restores the bank it
        signalled from, and sends the same signal on the crank by hand.
        The two runs are recorded identically, field for field."""
        entry = next(one for one in corpus()['machines']
                     if one['name'] == 'Calculator')
        pairs = list(zip(entry['script'], entry['requests']))
        index = next(position for position, (step, _one) in enumerate(pairs)
                     if (step.get('signal') or {}).get('name') == 'Stroke')
        _run, triggered = pairs[index + 1]
        self.assertEqual(pairs[index + 2][0].get('restore'), 'd')
        by_hand_step, _bank = pairs[index + 3]
        self.assertEqual(by_hand_step['signal'],
                         {'name': 'crank', 'by': 360.0, 'duration': 2.0})
        _run, by_hand = pairs[index + 4]
        self.assertEqual(triggered, by_hand)


class TriggerInventoryTest(TestCase):
    """The two inventory entries of an instruction, tested directly as
    the others are."""

    def doctored(self, keep):
        """The committed corpus with the `Calculator`'s signals naming an
        instruction filtered to `keep`, each with the run after it."""
        machines = []
        for entry in corpus()['machines']:
            copy = dict(entry)
            script, requests = [], []
            declared = entry['document']['instructions']
            skipping = False
            for step, recorded in zip(entry['script'], entry['requests']):
                name = (step.get('signal') or {}).get('name')
                if skipping and 'run' in step:
                    skipping = False
                    continue
                if name in declared and name not in keep:
                    skipping = True
                    continue
                script.append(step)
                requests.append(recorded)
            copy['script'], copy['requests'] = script, requests
            machines.append(copy)
        return machines

    def test_a_corpus_playing_no_instruction_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        missing = uncovered_features(self.doctored(()))
        self.assertIn('an instruction signalled BY a travel', missing)
        self.assertIn('an instruction signalled TO a target', missing)

    def test_a_corpus_playing_only_the_relative_form_is_refused(self):
        from tools.generate_machine_corpus import uncovered_features

        missing = uncovered_features(self.doctored(('Stroke',)))
        self.assertNotIn('an instruction signalled BY a travel', missing)
        self.assertIn('an instruction signalled TO a target', missing)


class CorpusDocumentAgreesWithTheGoldenTest(TestCase):
    """Task 5.6 of `play-the-instruction`: the corpus's own copy of the
    `Calculator` document is the committed golden one, and the only
    table this cycle moved is `instructions`.

    Asserted rather than inspected: the golden document was recorded
    before the fixture declared an instruction, and every other key of
    it must still be the one it was -- which is the design's claim that
    the meaning an instruction now has reaches no key of the document.
    """

    def test_the_corpus_copy_is_the_committed_golden_document(self):
        import os

        from tools.generate_machine_corpus import DOCUMENT_KEYS

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'machine_documents', 'calculator.json')
        with open(path) as handle:
            golden = json.load(handle)
        entry = next(one for one in corpus()['machines']
                     if one['name'] == 'Calculator')
        for key in DOCUMENT_KEYS:
            self.assertEqual(entry['document'].get(key), golden.get(key), key)

    def test_the_instructions_table_carries_exactly_the_two_declared(self):
        entry = next(one for one in corpus()['machines']
                     if one['name'] == 'Calculator')
        self.assertEqual(entry['document']['instructions'], {
            'Set four': {'targets': {'operand': 4}, 'duration': 0.5},
            'Stroke': {'by': {'crank': 360.0}, 'duration': 2.0},
        })
