# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A model with a `State` publishes a version 8 document.

Three cycles made a machine with a `State` sayable and each ended on the same
sentence: a model with a `State` cannot be published or viewed. This is the
publication half. The
originating project is `projects/Calculators/Curta-Type-I-3x`, whose
model with a `State` reproduces its operating model's registers at every stroke
end and is worth nothing to its pilot until a browser can crank it.

Every expected value here is computed BY HAND or read from the
declaration it is published from; no expectation is taken from the
implementation.
"""

import json

from machinome.simulation import Sim
from machinome.units.label import Label

from .base import BaseNodeTest

def moved(sim, input_id, **words):
    """`input_id` signalled, and run for its one second."""
    sim.signal(input_id, **words)
    return sim.run(1)


def admitted(ran, input_id):
    """The travel `ran` reports of the one signal on `input_id`."""
    found, = [one for one in ran.signals if one.input == input_id]
    return found.admitted



def text(graph):
    """One published expression graph as the document's own text."""
    from machinome.expression_graph import GraphValue, as_node

    return str(GraphValue(as_node(graph)))


def compiled(node_class):
    """The compiled machine of one fixture, through the
    simulation that compiles it."""
    from machinome.simulation.enumeration import bind_declared_defaults

    node = node_class()
    bind_declared_defaults(node)
    sim = Sim(node)
    return sim._machine


class RetainedLawTest(BaseNodeTest):
    """(2.1) The graphs `_checked_law` builds are what this cycle
    publishes, and today it throws them away."""

    def test_a_compiled_relation_exposes_one_law_graph_per_target(self):
        from .machine_project.counter import Counter

        machine = compiled(Counter)
        relation = machine.relations[0]
        self.assertEqual(relation.target_ids, ('units', 'tens'))
        graphs = relation.law_graphs
        self.assertEqual(len(graphs), 2)
        # `(units + 1) % 10` and `(tens + (units == 9)) % 10`, as the
        # inspection applied them to one token per source.
        self.assertEqual(text(graphs[0]), '((units + 1) % 10)')
        self.assertEqual(text(graphs[1]), '((tens + (units == 9)) % 10)')

    def test_the_callable_is_still_what_a_commit_calls(self):
        """Nothing about the executor's request path changes."""
        from .machine_project.counter import Counter, advance

        machine = compiled(Counter)
        relation = machine.relations[0]
        self.assertIsNot(relation.law, relation.law_graphs)
        self.assertEqual(relation.commit(machine.bank, 'crank', 360.0),
                         {'units': 1, 'tens': 0})
        del advance


class PublishedObjectTest(BaseNodeTest):
    """(2.3, 2.7, 2.8) The `machine` object: what compile time decided,
    in one fixed order, and nothing a run computes."""

    KEYS = ['identity', 'clock', 'own', 'commits', 'bounds', 'limits',
            'rates', 'plays']

    def test_the_object_carries_its_keys_in_a_fixed_order(self):
        from .machine_project.counter import Counter

        machine = compiled(Counter)
        published = machine.published(dict(machine.initial.values))
        self.assertEqual(list(published), self.KEYS)

    def test_republishing_an_unchanged_machine_gives_an_equal_object(self):
        from .machine_project.pawl import Pawl

        machine = compiled(Pawl)
        initial = dict(machine.initial.values)
        first = json.dumps(_written(machine.published(initial)))
        second = json.dumps(_written(machine.published(initial)))
        self.assertEqual(first, second)

    def test_every_machine_names_its_clock_time(self):
        """The clock reaches a pose only through a motor's part, and
        every machine publishes its name, `time`."""
        from .machine_project.counter import Counter
        from .machine_project.pendulum import Regulator

        self.assertEqual(compiled(Counter).published({})['clock'], 'time')
        self.assertEqual(compiled(Regulator).published({})['clock'], 'time')

    def test_the_limits_are_the_two_a_machine_path_reaches(self):
        """(2.8) The engine never searches, never bisects and never
        compares two increments, so the other three running limits would
        state a contract this discipline has not got."""
        from machinome.simulation.solving import (_CROSSING_TOLERANCE,
                                                   _MAX_CROSSINGS)

        from .machine_project.counter import Counter

        limits = compiled(Counter).published({})['limits']
        self.assertEqual(limits, {'crossing_tolerance': _CROSSING_TOLERANCE,
                                  'max_crossings': _MAX_CROSSINGS})

    def test_two_machines_differing_only_in_a_range_differ_in_identity(self):
        """(2.7) A bank taken against one machine is refused against
        another, and a changed range moves the stops."""
        from .machine_project.pawl import Stroke, TwoStops

        first = compiled(Stroke).published({})['identity']
        second = compiled(TwoStops).published({})['identity']
        self.assertNotEqual(first, second)

    def test_compiling_one_machine_twice_gives_one_identity(self):
        from .machine_project.register import Register

        self.assertEqual(compiled(Register).published({})['identity'],
                         compiled(Register).published({})['identity'])


def _written(published):
    """`published` with every native expression graph rendered as the
    document's own text, so two publications compare as JSON."""
    if isinstance(published, dict):
        return {key: _written(value) for key, value in published.items()}
    if isinstance(published, list):
        return [_written(value) for value in published]
    if isinstance(published, (str, int, float, bool)) or published is None:
        return published
    return text(published)


class PublishedCommitTest(BaseNodeTest):
    """(2.4) One entry per committing relation, in the tree's own
    order: what it reads, what it writes, and what it fires on."""

    KEYS = ['sources', 'targets', 'at', 'law', 'shapes', 'description',
            'stated_by']

    def commits(self, node_class):
        machine = compiled(node_class)
        return _written(machine.published({})['commits'])

    def test_a_commit_publishes_its_ends_its_event_and_its_law(self):
        from .machine_project.counter import Counter

        commits = self.commits(Counter)
        self.assertEqual(len(commits), 1)
        entry = commits[0]
        self.assertEqual(list(entry), self.KEYS)
        self.assertEqual(entry['sources'], ['crank', 'units', 'tens'])
        self.assertEqual(entry['targets'], ['units', 'tens'])
        self.assertEqual(entry['at'], {'primitive': 'floor',
                                       'level': '(crank / 360)'})
        # `(units + 1) % 10` and `(tens + (units == 9)) % 10`, with
        # every `%` DESUGARED to the floored remainder the executor
        # computes: read by what they mean, because the producer-local
        # `let(...)` this helper renders is what the document's own
        # binding pass replaces (design section 16).
        self.assertEqual(
            [evaluated(expression, {'units': 9, 'tens': 0})
             for expression in entry['law']], [0.0, 1.0])
        self.assertEqual(
            [evaluated(expression, {'units': 3, 'tens': 7})
             for expression in entry['law']], [4.0, 7.0])
        self.assertEqual(entry['shapes'], {'crank': 'affine'})
        self.assertEqual(entry['stated_by'], 'Counter')
        self.assertIn('commits', entry['description'])

    def test_the_entries_are_in_the_trees_own_order(self):
        from .machine_project.register import Register

        commits = self.commits(Register)
        self.assertEqual([entry['targets'] for entry in commits],
                         [['w0.digit', 'w1.digit', 'w2.digit'],
                          ['w0.digit'], ['w1.digit'], ['w2.digit']])

    def test_an_event_level_reading_the_state_it_commits_publishes_it(self):
        from .machine_project.clearing import Clearer

        entry = self.commits(Clearer)[0]
        self.assertEqual(entry['at']['primitive'], '>=')
        self.assertIn('dial.digit', entry['at']['level'])
        self.assertEqual(entry['targets'], ['dial.digit'])

    def test_a_relation_an_input_cannot_move_is_not_listed_for_it(self):
        """`operand` is a SOURCE of the stroke and moves its level by
        nothing, so the entry names the crank alone: a consumer does not
        examine the relation for an input that can never fire it."""
        from .machine_project.register import Register

        commits = self.commits(Register)
        self.assertEqual(commits[0]['sources'][:2], ['crank', 'operand'])
        self.assertEqual(commits[0]['shapes'], {'crank': 'affine'})
        self.assertEqual(commits[1]['shapes'], {'ring': 'affine'})

    def test_a_kinked_event_level_says_so(self):
        from .machine_project.counter import KinkedCounter

        self.assertEqual(self.commits(KinkedCounter)[0]['shapes'],
                         {'crank': 'kinked'})

    def test_a_numeric_law_publishes_a_literal_and_never_a_null(self):
        """A commit's law IS the value written, so a constant is a real
        answer and not an absent one."""
        from .machine_project.units import Scaled

        self.assertEqual(self.commits(Scaled)[0]['law'], ['4.0'])


class PublishedBoundTest(BaseNodeTest):
    """(2.5, 2.6) One entry per COMPILED CONSTRAINT -- one side of one
    bounded coordinate's declared range -- and where a request stops."""

    KEYS = ['coordinate', 'side', 'unit', 'value', 'bound', 'plan',
            'shapes', 'node', 'joint', 'description']

    def bounds(self, node_class):
        machine = compiled(node_class)
        return _written(machine.published({})['bounds'])

    def test_a_numeric_range_publishes_its_chain(self):
        from .machine_project.pawl import Stroke

        bounds = self.bounds(Stroke)
        self.assertEqual(len(bounds), 2)
        low, high = bounds
        self.assertEqual(list(low), self.KEYS)
        self.assertEqual([low['side'], high['side']], ['low', 'high'])
        for entry in bounds:
            self.assertEqual(entry['coordinate'], 'plate.lift')
            self.assertEqual(entry['unit'], 'mm')
            self.assertEqual(entry['node'], 'Plate')
            self.assertEqual(entry['joint'], 'lift')
            self.assertEqual(entry['value'], 'lift')
            self.assertIsNone(entry['plan'])
            self.assertEqual(entry['shapes'],
                             {'lift': {'level': 'affine', 'jumps': []}})
        self.assertEqual(low['bound'], 0.0)
        self.assertEqual(high['bound'], 9.0)

    def test_the_level_is_the_consumers_own_subtraction(self):
        """Publishing it as well would publish the bound twice."""
        from .machine_project.pawl import Stroke

        for entry in self.bounds(Stroke):
            self.assertNotIn('level', entry)

    def test_a_ratchet_publishes_a_bound_reading_its_own_coordinate(self):
        from .machine_project.pawl import Pawl

        bounds = self.bounds(Pawl)
        self.assertEqual(len(bounds), 1)
        entry = bounds[0]
        self.assertEqual(entry['side'], 'low')
        self.assertEqual(entry['coordinate'], 'crank_dial.turn')
        self.assertEqual(entry['value'], 'crank')
        self.assertEqual(entry['bound'], '(6.0 * floor((_own / 6.0)))')
        self.assertEqual(entry['plan']['jumps'][0]['primitive'], 'floor')
        self.assertEqual(entry['shapes']['crank']['level'], 'affine')
        self.assertEqual(len(entry['shapes']['crank']['jumps']),
                         len(entry['plan']['jumps']))

    def test_a_freeze_publishes_both_sides_reading_the_own_coordinate(self):
        from .machine_project.freeze import Freeze

        bounds = self.bounds(Freeze)
        self.assertEqual([entry['side'] for entry in bounds],
                         ['low', 'high'])
        for entry in bounds:
            self.assertIn('_own', entry['bound'])
            self.assertIn('crank', entry['bound'])
            self.assertIn('selector', entry['value'])
            self.assertIn('<', [jump['primitive']
                                for jump in entry['plan']['jumps']])

    def test_two_bounds_carrying_a_floor_get_two_published_names(self):
        """(2.6) A placeholder repeated across two plans would let the
        binding pass share one subtree between two jump nodes."""
        from .machine_project.freeze import Freeze

        bounds = self.bounds(Freeze)
        minted = [jump['name'] for entry in bounds
                  for jump in entry['plan']['jumps']]
        self.assertEqual(len(minted), len(set(minted)))
        self.assertEqual(len(minted), 4)

    def test_a_decorative_range_publishes_as_a_constant(self):
        from .machine_project.decorative import Decorative

        bounds = self.bounds(Decorative)
        self.assertEqual(len(bounds), 2)
        for entry in bounds:
            self.assertEqual(entry['value'], '0.0')
            self.assertEqual(entry['shapes'], {})

    def test_a_chain_through_a_port_carries_no_port(self):
        from .machine_project.calculator import Calculator

        bounds = self.bounds(Calculator)
        knob = [entry for entry in bounds
                if entry['coordinate'] == 'knob.travel']
        self.assertEqual(len(knob), 2)
        for entry in knob:
            self.assertIn('setting', entry['value'])
            self.assertNotIn('shaft', entry['value'])
            self.assertNotIn('shaft', entry['bound'])

    def test_a_machine_document_publishes_no_spans_table(self):
        from .machine_project.pawl import Pawl

        self.assertNotIn('spans', compiled(Pawl).published({}))


def evaluated(expression, values):
    """`expression` -- one published law, as TEXT -- evaluated under the
    DOCUMENT's own expression semantics, whose `%` is the truncated
    remainder both runtimes already agree on."""
    from machinome.core.expressions import parse
    from machinome.expression_graph import GraphValue

    return GraphValue(parse(expression)).evaluate(values)


class PublishedRemainderTest(BaseNodeTest):
    """(2.4a, 2.4b, 2.4c) A published commit law says what the EXECUTOR
    computed, which is not always what the author's text spells.

    The executor calls the project's own Python callable with the bank's
    numbers, and Python's float `%` is FLOORED; the document's `%` is
    the truncated remainder in both runtimes. A law graph published as
    written would therefore not mean what the executor computed.
    """

    def test_a_law_over_a_negative_operand_publishes_what_is_banked(self):
        from .machine_project.register import Register
        from machinome.simulation.enumeration import bind_declared_defaults

        node = Register()
        bind_declared_defaults(node)
        sim = Sim(node)
        moved(sim, 'operand', to=-1)
        request = moved(sim, 'crank', by=360.0)
        self.assertEqual(len(request.commits), 1)
        written = request.commits[0].targets
        # BY HAND: the register stands at 000 and the operand is -1, so
        # the total is -1 and the three digits are 9, 9, 9 -- the
        # wrap-around a subtracting machine shows.
        self.assertEqual(written, {'w0.digit': 9, 'w1.digit': 9,
                                   'w2.digit': 9})

        published = _written(sim._machine.published({})['commits'][0])
        values = {'crank': request.commits[0].signals['crank'], 'operand': -1,
                  'w0.digit': 0, 'w1.digit': 0, 'w2.digit': 0}
        for identifier, expression in zip(published['targets'],
                                          published['law']):
            self.assertEqual(evaluated(expression, values),
                             written[identifier], expression)

    def test_the_desugaring_reproduces_pythons_own_remainder(self):
        """(2.4b) CPython's `float_rem` is `fmod` plus ONE correcting
        addition, so the document's own vocabulary reproduces it with
        the same single rounding."""
        import random
        import struct

        from machinome.core.expressions import parse
        from machinome.expression_graph import (GraphValue, as_node,
                                                floored_remainders, symbol)

        graph, = floored_remainders([as_node(symbol('a') % symbol('b'))])
        rendered = parse(str(GraphValue(graph)))

        def desugared(a, b):
            return GraphValue(rendered).evaluate({'a': a, 'b': b})

        for a, b in ((-1.0, 10.0), (1.0, -10.0), (-7.0, -3.0),
                     (5.5, -2.0), (-5.5, 2.0), (1e308, -3.0)):
            self.assertEqual(desugared(a, b), a % b, (a, b))

        def finite():
            while True:
                value = struct.unpack('<d', struct.pack(
                    '<Q', random.getrandbits(64)))[0]
                if value == value and abs(value) != float('inf'):
                    return value

        random.seed(20260917)
        pairs = []
        for _index in range(2000):
            pairs.append((random.uniform(-10, 10), random.uniform(-10, 10)))
            pairs.append((random.uniform(-1e12, 1e12),
                          random.uniform(-1e-6, 1e-6)))
            pairs.append((finite(), finite()))
        zeros = 0
        for a, b in pairs:
            if b == 0.0:
                continue
            want = a % b
            got = desugared(a, b)
            if want == 0.0 and got == 0.0:
                # The ONE stated exception: Python gives the zero the
                # DIVISOR's sign and the desugaring gives `+0.0`. The
                # two compare equal as numbers in both runtimes, and
                # nothing in the published vocabulary distinguishes
                # them.
                zeros += 1
                continue
            self.assertEqual(got, want, (a, b))
        self.assertGreater(len(pairs), 5000)

    def test_a_chain_a_bound_and_a_level_keep_the_documents_remainder(self):
        """(2.4b) The framework EVALUATES those through the graph, whose
        `%` is `fmod`, so a published graph already says what the clip
        computed; desugaring one would make the document disagree with
        the framework."""
        from .machine_project.units import JumpsOnly

        published = _written(compiled(JumpsOnly).published({}))
        self.assertIn('%', published['commits'][0]['law'][0])
        self.assertNotIn('%', published['commits'][0]['at']['level'])

    def test_a_number_that_divides_is_written_short(self):
        from machinome.expression_graph import (GraphValue, as_node,
                                                floored_remainders, symbol)

        for divisor in (360, -4, 7.5, -0.1):
            graph, = floored_remainders([as_node(symbol('a') % divisor)])
            written = str(GraphValue(graph))
            self.assertNotIn('!=', written)
            for a in (0.0, 30.0, -30.0, 359.999, -360.0, -407.3, 1e-9,
                      -1e-9, 1e12 + 0.5, -1e12 - 0.5):
                self.assertEqual(evaluated(written, {'a': a}), a % divisor,
                                 (a, divisor))

    def test_a_graph_without_a_remainder_is_itself(self):
        from machinome.expression_graph import (as_node, floored_remainders,
                                                symbol)

        node = as_node(3 * symbol('a') + 1)
        self.assertIs(floored_remainders([node])[0], node)

    def test_an_event_level_cannot_carry_a_remainder_at_all(self):
        """`%` IS a jump, and an `at` admits exactly one jump node which
        must be a floor, ceil, sign or comparison."""
        from machinome.math import floor
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, State
        from machinome.simulation import MachineError

        from .machine_project.parts import Dial

        class Remainders(AssemblyNode):
            crank = Driver(default=0.0, unit=Label('deg'))
            count = State(default=0, dtype=int)
            dial = Dial()

            (crank & count).commits(
                count,
                at=lambda sources, targets: (lambda crank, count:
                                             floor(crank % 360)),
                law=lambda sources, targets: (lambda crank, count: count + 1))

        with self.assertRaises(MachineError) as caught:
            Sim(Remainders())
        self.assertIn('ONE jump node', str(caught.exception))

    def test_the_three_existing_remainder_fixtures_are_unmoved(self):
        """(2.4c) `counter`, `register` and `units` all run on
        NON-NEGATIVE operands, so the rewrite changes neither what they
        bank nor what their published law means."""
        from .machine_project.counter import Counter
        from .machine_project.register import Register
        from .machine_project.units import JumpsOnly

        for klass, values, expected in (
                (Counter, {'crank': 3600.0, 'units': 9, 'tens': 0},
                 [0.0, 1.0]),
                (Register, {'crank': 360.0, 'operand': 1, 'w0.digit': 9,
                            'w1.digit': 0, 'w2.digit': 0}, [0.0, 1.0, 0.0]),
                (JumpsOnly, {'crank': 4320.0, 'value': 0}, [2.0])):
            published = _written(compiled(klass).published({}))
            found = [evaluated(expression, values)
                     for expression in published['commits'][0]['law']]
            self.assertEqual(found, expected, klass.__name__)
        # And the BANK is what it always was: the executor calls the
        # project's own callable, which this cycle does not touch.
        sim = Sim(Counter())
        request = moved(sim, 'crank', by=3610.0)
        self.assertEqual(
            [one.targets for one in request.commits],
            [{'units': index + 1, 'tens': 0} for index in range(9)]
            + [{'units': 0, 'tens': 1}])
        self.assertEqual(sim.state, {'crank': 3610.0, 'tens': 1,
                                     'time': 1.0, 'units': 0})

    def test_an_integer_state_takes_the_nearest_whole_native_unit(self):
        """(2.4c) `State.committed` is Python's `round`: the nearest
        whole native unit, an exact half to the EVEN one, and `scale`
        applied nowhere."""
        from machinome.simulation.state import State

        rounded = State(default=0, dtype=int)
        for value, expected in ((0.5, 0), (1.5, 2), (2.5, 2), (3.5, 4),
                                (-0.5, 0), (-1.5, -2), (8.9999, 9)):
            self.assertEqual(rounded.committed(value), expected, value)
        scaled = State(default=0.0, scale=10.0)
        self.assertEqual(scaled.committed(4.0), 4.0)


class OwnNameTest(BaseNodeTest):
    """(3.1, 3.2) `$own` cannot travel, so the name is MINTED and
    DECLARED."""

    def test_dollar_own_is_not_a_name_of_the_expression_language(self):
        """(3.1) The document's grammar admits exactly ONE `$`-name,
        `$t`, so a bound published with `$own` would not tokenize. This
        test exists to pin WHY the minted name is there."""
        from machinome.core.expressions import (ExpressionError, _NAME_RE,
                                                  parse)

        self.assertIsNone(_NAME_RE.fullmatch('$own'))
        self.assertIsNotNone(_NAME_RE.fullmatch('$t'))
        self.assertIsNotNone(parse('$t + 1'))
        with self.assertRaises(ExpressionError):
            parse('$own + 1')

    def test_the_minted_name_is_declared_and_read_by_every_bound(self):
        from .machine_project.pawl import Pawl

        published = _written(compiled(Pawl).published({}))
        self.assertEqual(published['own'], '_own')
        self.assertIn('_own', published['bounds'][0]['bound'])

    def test_a_driver_named_own_lengthens_the_minted_name(self):
        """(3.2) A tree declaring a driver literally named `_own`."""
        from machinome.math import floor
        from machinome.motion.joints import Revolute
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, State
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.parts import Dial
        from .machine_project.pawl import PITCH

        class Named(AssemblyNode):
            _own = Driver(default=0.0, unit=Label('deg'))
            count = State(default=0, dtype=int)

            dial = Dial(turn=Revolute(
                axis=(0, 0, 1),
                range=(lambda turn: PITCH * floor(turn / PITCH), None)))

            (_own & count).commits(
                count,
                at=lambda sources, targets: (lambda own, count:
                                             floor(own / 360)),
                law=lambda sources, targets: (lambda own, count: count + 1))

            _own.drives(dial.turn)

        node = Named()
        bind_declared_defaults(node)
        machine = Sim(node)._machine
        published = _written(machine.published({}))
        self.assertEqual(published['own'], '__own')
        self.assertIn('__own', published['bounds'][0]['bound'])
        self.assertIn('_own', machine.published_names())


class CompiledForPublicationTest(BaseNodeTest):
    """(2.9) `machine_of(root)` on `program_of`'s shape: the published
    machine is the simulation's BY CONSTRUCTION, and the tree is left
    exactly as it was found."""

    def snapshots(self, node):
        from machinome.simulation.solving import _snapshots

        return [(type(target).__name__, dict(states))
                for target, states in _snapshots(node)]

    def operations(self, node):
        return [operation.serialized
                for operation in node.units_dial.operations]

    def test_the_compile_returns_the_machine_and_its_rest_bank(self):
        from machinome.simulation.executor import Machine, machine_of
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.counter import Counter

        node = Counter()
        bind_declared_defaults(node)
        machine, initial = machine_of(node)
        self.assertIsInstance(machine, Machine)
        self.assertEqual(initial, {'crank': 0, 'units': 0, 'tens': 0,
                                   'time': 0.0})

    def test_publication_leaves_a_posed_tree_as_it_found_it(self):
        from machinome.simulation.executor import machine_of
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.counter import Counter

        node = Counter()
        bind_declared_defaults(node)
        sim = Sim(node)
        moved(sim, 'crank', by=750.0)
        self.assertEqual(sim.state, {'crank': 750.0, 'units': 2, 'tens': 0,
                                     'time': 1.0})
        before_states = self.snapshots(node)
        before_operations = self.operations(node)

        machine_of(node)

        self.assertEqual(self.snapshots(node), before_states)
        self.assertEqual(self.operations(node), before_operations)

    def test_a_stateless_root_compiles_its_machine(self):
        """Every document carries its machine, so a root with no `State`
        compiles one too: no commit, its bank its drivers and the
        clock."""
        from machinome.core.serializer import compiled_machine
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.counter import Stateless

        node = Stateless()
        bind_declared_defaults(node)
        machine, bank = compiled_machine(node)
        self.assertEqual(machine.relations, ())
        self.assertEqual(bank, {'crank': 0, 'time': 0.0})


def document(node):
    """The document a producer assembles for `node`, minus the two keys
    a producer owns: the model paths it resolves, and `pieces`."""
    from .base import published_document

    return published_document(node)


def published(node_class):
    from machinome.simulation.enumeration import bind_declared_defaults

    node = node_class()
    bind_declared_defaults(node)
    return document(node)


class StatesTableTest(BaseNodeTest):
    """(4.3) The `states` table beside `drivers`, under exactly the
    drivers table's rules -- and the split IS the handle rule."""

    def test_states_publish_their_declarations(self):
        from .machine_project.register import Register

        body = published(Register)
        self.assertEqual(sorted(body['states']),
                         ['w0.digit', 'w1.digit', 'w2.digit'])
        self.assertEqual(body['states']['w0.digit'],
                         {'default': 0, 'range': [0, 9], 'unit': None,
                          'dtype': 'int', 'scale': None})
        self.assertEqual(sorted(body['drivers']),
                         ['crank', 'operand', 'ring'])

    def test_a_scaled_state_publishes_its_scale_verbatim(self):
        from .machine_project.units import Scaled

        body = published(Scaled)
        self.assertEqual(body['states']['value'],
                         {'default': 0.0, 'range': None, 'unit': 'digit',
                          'dtype': None, 'scale': 10.0})

    def test_the_two_tables_name_disjoint_ids(self):
        from .machine_project.calculator import Calculator

        body = published(Calculator)
        self.assertEqual(set(body['drivers']) & set(body['states']), set())

    def test_a_state_is_not_a_handle(self):
        from .machine_project.register import Register

        body = published(Register)
        self.assertNotIn('controls', body)
        for entry in body['instructions'].values():
            named = set(entry.get('targets', {})) | set(entry.get('by', {}))
            self.assertEqual(named & set(body['states']), set())

    def test_every_free_name_of_every_pose_expression_resolves(self):
        from machinome.core.expressions import parse
        from machinome.expression_graph import postorder

        from .machine_project.calculator import Calculator

        body = published(Calculator)
        known = set(body['drivers']) | set(body['states'])
        known |= {entry['name'] for entry in body.get('bindings', ())}
        known.add(body['machine']['clock'])

        def names(text):
            return {node.text for node in postorder([parse(str(text))])
                    if node.kind == 'name'}

        def walk(node):
            for operation in node['operations']:
                slots = ([operation[1]] if operation[0] == 'r'
                         else list(operation[1]))
                for slot in slots:
                    if isinstance(slot, str):
                        self.assertLessEqual(names(slot), known, slot)
            for child in node.get('children', ()):
                walk(child)

        walk(body['root'])


class MachineObjectInTheDocumentTest(BaseNodeTest):
    """(4.5, 4.6) The object travels in the document's own binding pass,
    and no minted name can collide with anything it reads."""

    def test_the_object_stands_beside_the_tables_and_ahead_of_root(self):
        from .machine_project.counter import Counter

        body = published(Counter)
        keys = [key for key in body if key != 'root']
        self.assertEqual(keys, ['format', 'version', 'drivers', 'states',
                                'instructions', 'bindings', 'machine',
                                'places'])
        self.assertNotIn('program', body)
        self.assertNotIn('controls', body)

    def test_every_published_expression_is_text_and_carries_no_let(self):
        from .machine_project.calculator import Calculator

        body = published(Calculator)
        rendered = json.dumps(body)
        self.assertNotIn('let(', rendered)

    def test_a_subexpression_shared_with_the_geometry_is_published_once(self):
        """The machine block's slots are compiled in the SAME pass as the
        tree's, so a subexpression a commit law shares with the pose
        expression that displays it appears once as a `bindings` entry.
        """
        from .machine_project.register import Register

        body = published(Register)
        table = {entry['name'] for entry in body.get('bindings', ())}
        self.assertTrue(table)
        rendered = json.dumps(body['machine'])
        self.assertTrue(any(name in rendered for name in table),
                        'no expression of the block references the shared table')

    def test_a_minted_binding_name_collides_with_nothing_it_reads(self):
        from .machine_project.pawl import Pawl

        body = published(Pawl)
        minted = {entry['name'] for entry in body.get('bindings', ())}
        block = body['machine']
        self.assertEqual(minted & set(body['drivers']), set())
        self.assertEqual(minted & set(body['states']), set())
        self.assertNotIn(block['own'], minted)
        jumps = {jump['name'] for entry in block['bounds']
                 if entry['plan'] for jump in entry['plan']['jumps']}
        self.assertEqual(minted & jumps, set())


class ReaimedGateTest(BaseNodeTest):
    """(4.7) The gate is not deleted; it is re-aimed at the PRODUCER."""

    def test_a_tree_without_its_machine_is_refused(self):
        """Every document carries its machine: a body assembled without
        one is refused naming the root class, a stateless one too."""
        from machinome.core.serializer import (MachineDocumentError,
                                                document_body)
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.counter import Counter, Stateless

        for node_class in (Counter, Stateless):
            with self.subTest(node_class.__name__):
                node = node_class()
                bind_declared_defaults(node)
                with self.assertRaises(MachineDocumentError) as caught:
                    document_body(node, {}, {}, {})
                message = str(caught.exception)
                self.assertIn(node_class.__name__, message)
                self.assertIn('without its compiled machine', message)

    def test_a_tree_with_its_machine_publishes(self):
        from .machine_project.counter import Counter

        self.assertEqual(published(Counter)['version'], 18)


class ClockAndAnimationVariableTest(BaseNodeTest):
    """(5.4, 5.5) What the `animation` object says of a machine that
    moves as time passes, and how a state is bound for publication."""

    def test_no_document_carries_an_animation(self):
        """Ruling 9: the `animation` object paced a timeline, and there
        is none."""
        from .machine_project.pendulum import Clockless, Regulator

        for body in (published(Regulator), published(Clockless)):
            self.assertNotIn('animation', body)

    def test_a_state_binds_through_the_same_resolver_as_a_driver(self):
        """(5.5) `drive_tree` binds a declared STATE through the same
        `resolve` callback, in the same pass, while the table it returns
        holds drivers only."""
        from machinome.core.serializer import symbolic_document
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.register import Register

        node = Register()
        bind_declared_defaults(node)
        with symbolic_document(node) as (declarations, _instructions):
            self.assertEqual(sorted(declarations),
                             ['crank', 'operand', 'ring'])
            faces = [child for child in node.w0.render()
                     if child.name == 'face']
            self.assertEqual(str(faces[0].turn.value), '(36.0 * w0.digit)')

    def test_a_control_on_a_machine_root_is_admitted_in_both_places(self):
        """A control sends signals, which a machine with a `State` takes,
        so a root with a `State` carrying one passes the publication walk and
        `Sim` construction, which compiles it from its coordinate's
        chain (design section 15 of ``unify-the-simulation-model``; the
        refusal this test held in both places is gone)."""
        from machinome.core.serializer import symbolic_document
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, State, Turn
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.counter import advance, strokes
        from .machine_project.parts import Dial

        class Controlled(AssemblyNode):
            crank = Driver(default=0, unit=Label('deg'))
            units = State(default=0, range=(0, 9), dtype=int)
            tens = State(default=0, range=(0, 9), dtype=int)

            crank_dial = Dial()

            controls = {'handle': Turn(crank_dial, crank)}

            (crank & units & tens).commits((units, tens), at=strokes,
                                           law=advance)

            crank.drives(crank_dial.turn)

        node = Controlled()
        bind_declared_defaults(node)
        with symbolic_document(node) as (declarations, _instructions):
            self.assertIn('crank', declarations)
        sim = Sim(Controlled())
        [control] = sim._machine.controls
        self.assertEqual((control.name, control.kind, control.input,
                          control.coordinate),
                         ('handle', 'turn', 'crank', 'crank_dial.turn'))
        self.assertEqual(
            sim._machine.published_controls()['handle']['per_unit'], 1.0)

    def test_a_version_eight_document_never_carries_controls(self):
        from .machine_project.counter import Counter

        self.assertNotIn('controls', published(Counter))


def _instructed(declare=True):
    """A root with a `State` declaring an ABSOLUTE and a RELATIVE instruction,
    each naming a declared DRIVER.

    Declared here rather than in `machine_project/` because it exists to
    pin a behaviour the machine's publication did not change, and a
    fixture whose own cycle's tests say what it means should not grow
    one.

    `declare=False` gives the SAME CLASS without the two declarations,
    which is how `play-the-instruction` checks that the meaning an
    instruction now has reaches no key of the document. The class name
    is the same either way on purpose: a published commit names the
    assembly that stated it, so two differently named classes would
    differ in `machine` for a reason that has nothing to do with
    instructions.
    """
    from machinome.node.assembly import AssemblyNode
    from machinome.simulation import Driver, Instruction, State

    from .machine_project.counter import DIGIT, advance, strokes
    from .machine_project.parts import Dial

    class Instructed(AssemblyNode):
        crank = Driver(default=0, unit=Label('deg'))
        units = State(default=0, range=(0, 9), dtype=int)
        tens = State(default=0, range=(0, 9), dtype=int)

        units_dial = Dial()
        tens_dial = Dial()

        if declare:
            instructions = {
                'Park': Instruction({'crank': 360.0}, duration=0.5),
                'Advance': Instruction(by={'crank': 10.0}, duration=0.5),
            }

        (crank & units & tens).commits((units, tens), at=strokes, law=advance)

        units.drives(units_dial.turn, ratio=DIGIT)
        tens.drives(tens_dial.turn, ratio=DIGIT)

    return Instructed


class InstructionsUnderAStateTest(BaseNodeTest):
    """(6.1, 6.3, 6.4) An instruction targeting a DRIVER is admitted,
    published, and is the named signal it states.

    the machine's publication's brief said "an instruction under a
    root with a `State` is refused today; keep it". It was not: `compile_machine`
    refused one only where its TARGET is a State. That correction is
    still pinned here, and the meaning the next cycle gave it is pinned
    beside it.
    """

    def test_both_forms_construct_and_both_are_played(self):
        """(6.1) The probe, as a test: each instruction is the named
        signal it states, over its declared duration."""
        sim = Sim(_instructed()())
        self.assertEqual(sorted(sim.instructions), ['Advance', 'Park'])
        sim.signal('Park')
        parked = sim.run(0.5)
        self.assertEqual([one.input for one in parked.signals], ['crank'])
        self.assertEqual(admitted(parked, 'crank'), 360.0)
        self.assertEqual(sim.state['crank'], 360.0)
        sim.signal('Advance')
        advanced = sim.run(0.5)
        self.assertEqual([one.input for one in advanced.signals], ['crank'])
        self.assertEqual(admitted(advanced, 'crank'), 10.0)
        self.assertEqual(sim.state['crank'], 370.0)

    def test_a_document_publishes_every_instruction(self):
        """(6.3) A RELATIVE instruction is never omitted: every document
        is of the one form."""
        body = published(_instructed())
        self.assertEqual(body['version'], 18)
        self.assertEqual(body['instructions'], {
            'Advance': {'by': {'crank': 10.0}, 'duration': 0.5},
            'Park': {'targets': {'crank': 360.0}, 'duration': 0.5},
        })

    def test_an_instruction_naming_a_state_reaches_no_document(self):
        """(6.4) Structurally, and not by a filter in the table: the
        compile refuses it at simulation construction, every producer
        compiles before it publishes, and the re-aimed gate refuses a
        tree with a `State` published without a machine."""
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, Instruction, State
        from machinome.simulation import MachineError

        from .machine_project.counter import advance, strokes
        from .machine_project.parts import Dial

        class Wrong(AssemblyNode):
            crank = Driver(default=0, unit=Label('deg'))
            units = State(default=0, range=(0, 9), dtype=int)
            tens = State(default=0, range=(0, 9), dtype=int)

            units_dial = Dial()
            tens_dial = Dial()

            instructions = {'Set': Instruction({'units': 4.0}, duration=0.5)}

            (crank & units & tens).commits((units, tens), at=strokes,
                                           law=advance)

        with self.assertRaises(MachineError) as caught:
            published(Wrong)
        message = str(caught.exception)
        self.assertIn("'Set'", message)
        self.assertIn('units', message)
        self.assertIn('State', message)

    def test_the_meaning_reaches_no_key_of_the_document(self):
        """(6.1 of `play-the-instruction`) A published instruction MEANS
        one request, and the document says NOTHING about it: declaring
        the two instructions changes the published document in its
        `instructions` table and nowhere else.

        This is the design's claim that a version 8 document published
        after an instruction has a meaning is byte for byte the one the
        same root published before it had one -- checked structurally
        here, and against the committed golden by `GoldenDocumentTest`.
        """
        def plain(root):
            # `mtime` is the SOURCE FILE's, and the root's own `name` is
            # the class's: neither is what this test is about.
            root['mtime'] = None
            root['name'] = None
            for child in root.get('children', ()):
                plain(child)
            return root

        speaking = published(_instructed())
        silent = published(_instructed(declare=False))
        plain(speaking['root'])
        plain(silent['root'])
        self.assertEqual(sorted(speaking), sorted(silent))
        self.assertNotEqual(speaking['instructions'], silent['instructions'])
        for key in sorted(speaking):
            if key == 'instructions':
                continue
            self.assertEqual(json.dumps(speaking[key], sort_keys=True),
                             json.dumps(silent[key], sort_keys=True), key)

    def test_an_instruction_naming_two_drivers_is_published(self):
        """An instruction naming several drivers is several signals sent
        together (design section 14 of ``unify-the-simulation-model``),
        so its document carries it as it is declared; one naming no
        driver still reaches no document. This test held the refusal of
        the first as well."""
        from machinome.simulation import MachineError

        from .machine_project import unsupported

        self.assertEqual(
            published(unsupported.TwoInputs)['instructions'],
            {'Sweep': {'by': {'crank': 360.0, 'ring': 90.0},
                       'duration': 1.0}})
        with self.assertRaises(MachineError) as caught:
            published(unsupported.NoInput)
        self.assertIn('names no driver', str(caught.exception))


class CalculatorFixtureTest(BaseNodeTest):
    """(8.2) The Curta-shaped fixture, driven through the interactions
    the corpus is built on: three strokes with a carry, a clearing
    sweep, a blocked reverse and a blocked selector move mid-stroke.

    Every expected value below is computed BY HAND from the constants
    `calculator.py` declares. Nothing here is read from the
    implementation.
    """

    def machine(self):
        from machinome.simulation.enumeration import bind_declared_defaults

        from .machine_project.calculator import Calculator

        node = Calculator()
        bind_declared_defaults(node)
        return Sim(node, record=64)

    def test_three_strokes_carry(self):
        sim = self.machine()
        moved(sim, 'operand', to=4)
        request = moved(sim, 'crank', by=1100.0)
        # `floor(crank / 360)` rises at 360, 720 and 1080; the request
        # ends at 1100, short of the fourth surface.
        self.assertEqual(len(request.commits), 3)
        self.assertEqual([one.targets['w0.digit'] for one in request.commits],
                         [4, 8, 2])
        self.assertEqual([one.targets['w1.digit'] for one in request.commits],
                         [0, 0, 1])
        self.assertEqual(sim.state['w0.digit'], 2)
        self.assertEqual(sim.state['w1.digit'], 1)
        self.assertEqual(sim.state['w2.digit'], 0)
        self.assertEqual(sim.state['w3.digit'], 0)
        self.assertEqual(admitted(request, 'crank'), 1100.0)

    def test_the_selector_is_frozen_while_the_crank_is_off_rest(self):
        sim = self.machine()
        moved(sim, 'crank', by=1100.0)
        # 1100 - 360 * 3 = 20 degrees into the fourth revolution, so the
        # crank is OFF REST and both bounds of the knob evaluate to the
        # value the coordinate held when the request started.
        request = moved(sim, 'setting', by=1.0)
        self.assertEqual(admitted(request, 'setting'), 0.0)
        self.assertEqual(sim.state['setting'], 0.0)
        self.assertTrue(request.stops)
        self.assertEqual({one.coordinate for one in request.stops},
                         {'knob.travel'})

    def test_the_ratchet_stops_the_reverse_at_the_seated_tooth(self):
        sim = self.machine()
        moved(sim, 'crank', by=1100.0)
        # The tooth the request BEGAN on: 6 * floor(1100 / 6) = 6 * 183
        # = 1098, two degrees back.
        request = moved(sim, 'crank', by=-30.0)
        self.assertEqual(sim.state['crank'], 1098.0)
        self.assertEqual(admitted(request, 'crank'), -2.0)
        self.assertEqual(len(request.commits), 0)
        self.assertEqual([one.coordinate for one in request.stops],
                         ['crank_dial.turn'])

    def test_a_clearing_sweep_zeroes_every_wheel(self):
        sim = self.machine()
        moved(sim, 'operand', to=4)
        moved(sim, 'crank', by=1100.0)
        request = moved(sim, 'ring', by=500.0)
        # The racks stand at 10 + 100 * place + 4 * (10 - digit), which
        # for (2, 1, 0, 0) is 42, 146, 250 and 350. Each wheel reached
        # is zeroed, and a wheel standing at zero has its rack at
        # 10 + 100 * place + 40, so w0 is reached a second time at 50
        # and w1 at 150, each writing the zero it already holds.
        self.assertEqual([one.signals['ring'] for one in request.commits],
                         [42.0, 50.0, 146.0, 150.0, 250.0, 350.0])
        self.assertEqual(sim.state['w0.digit'], 0)
        self.assertEqual(sim.state['w1.digit'], 0)
        self.assertEqual(sim.state['w2.digit'], 0)
        self.assertEqual(sim.state['w3.digit'], 0)

    def test_an_integer_state_landing_on_an_exact_half_takes_the_even(self):
        sim = self.machine()
        request = moved(sim, 'feed', by=350.0)
        # `(floor(feed / 100) * 2 + 1) / 2` at the three landings is
        # 1.5, 2.5 and 3.5, and `State.committed` takes the nearest
        # whole native unit with an exact half to the EVEN one.
        self.assertEqual([one.targets['halved'] for one in request.commits],
                         [2, 2, 4])
        self.assertEqual(sim.state['halved'], 4)


class GoldenDocumentTest(BaseNodeTest):
    """(10.1) The version 8 documents of five machines, pinned as
    committed fixture files and compared LITERALLY.

    A structural assertion would let a key change without a test
    failing, which is why the running cycles pinned their programs the
    same way. One field is normalized on both sides: each node's
    `mtime`, which is its SOURCE FILE's modification time and therefore
    a property of the checkout rather than of the document.
    """

    trees = {
        'counter': 'tests.machine_project.counter:Counter',
        'register': 'tests.machine_project.register:Register',
        'pawl': 'tests.machine_project.pawl:Pawl',
        'pendulum': 'tests.machine_project.pendulum:Regulator',
        'calculator': 'tests.machine_project.calculator:Calculator',
    }

    def factory(self, reference):
        from importlib import import_module

        module, _colon, name = reference.partition(':')
        return getattr(import_module(module), name)

    def normalized(self, root):
        root['mtime'] = None
        for child in root.get('children', ()):
            self.normalized(child)
        return root

    def golden(self, name):
        import os

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'machine_documents', f'{name}.json')
        with open(path) as handle:
            return handle.read()

    def test_each_machine_publishes_the_committed_document(self):
        for name, reference in sorted(self.trees.items()):
            with self.subTest(tree=name):
                body = published(self.factory(reference))
                self.normalized(body['root'])
                self.assertEqual(
                    json.dumps(body, indent=2, sort_keys=True) + '\n',
                    self.golden(name))

    def test_republishing_is_byte_identical(self):
        """The minted names included: two publications of one unchanged
        model must not differ because a name was minted differently."""
        for name, reference in sorted(self.trees.items()):
            with self.subTest(tree=name):
                klass = self.factory(reference)
                first = json.dumps(self.normalized(
                    published(klass)['root']), sort_keys=True)
                second = json.dumps(self.normalized(
                    published(klass)['root']), sort_keys=True)
                self.assertEqual(first, second)


class DeferredMachineImportTest(BaseNodeTest):
    """(4.4) The machine's compile is imported at ONE place in the
    producers, where a machine is compiled, which every document is
    published with: importing the serializer loads none of it
    (capability ``cli-startup-cost``)."""

    def test_importing_the_serializer_imports_no_machine_module(self):
        from .import_probe import probe

        result = probe('import machinome.core.serializer\n')
        self.assertEqual(result.status, 0, result.stderr)
        self.assertNotIn('machinome.simulation.executor', result.modules)
        self.assertNotIn('machinome.simulation.program', result.modules)

    def test_publishing_any_model_imports_it(self):
        from .import_probe import probe

        result = probe(
            'from machinome.core.serializer import compiled_machine\n'
            'from machinome.simulation.enumeration import '
            'bind_declared_defaults\n'
            'from tests.machine_project.counter import Stateless\n'
            'node = Stateless()\n'
            'bind_declared_defaults(node)\n'
            'machine, bank = compiled_machine(node)\n'
            'assert machine is not None\n')
        self.assertEqual(result.status, 0, result.stderr)
        self.assertIn('machinome.simulation.executor', result.modules)


def _names(expression, bindings):
    """Every free name `expression` reads, through the document's own
    ordered `bindings` table."""
    from machinome.core.expressions import parse
    from machinome.expression_graph import postorder

    found, pending, seen = set(), [expression], set()
    while pending:
        written = pending.pop()
        if isinstance(written, (int, float)):
            continue
        written = str(written)
        if written in seen:
            continue
        seen.add(written)
        for item in postorder([parse(written)]):
            if item.kind != 'name':
                continue
            if item.text in bindings:
                pending.append(bindings[item.text])
            else:
                found.add(item.text)
    return found


def _tree_reads(entry, bindings, found=None):
    """`{node path: names}` every pose expression of a published tree
    reads."""
    found = {} if found is None else found
    names = set()
    for operation in entry.get('operations', ()):
        for value in ([operation[1]] if operation[0] == 'r'
                      else operation[1]):
            names |= _names(value, bindings)
    for value in entry.get('flexible', {}).get('params', {}).values():
        names |= _names(value, bindings)
    found[entry['name']] = names
    for child in entry.get('children', ()):
        _tree_reads(child, bindings, found)
    return found


def _bindings(document):
    return {entry['name']: entry['expression']
            for entry in document.get('bindings', ())}


class OneFormTest(BaseNodeTest):
    """(4.1) Every machine publishes one form of document: version 18,
    its `machine` object with `rates` and `plays`, the clock the free
    name `time`, and no other key: no `program` and no `animation`."""

    KEYS = ['identity', 'clock', 'own', 'commits', 'bounds', 'limits',
            'rates', 'plays']

    def published(self, node_class):
        from .base import published_document

        return published_document(node_class())

    def test_the_serializer_has_one_version(self):
        from machinome.core import serializer

        self.assertEqual(serializer.DOCUMENT_VERSION, 18)
        others = sorted(name for name in vars(serializer)
                        if name.endswith('DOCUMENT_VERSION')
                        and name != 'DOCUMENT_VERSION')
        self.assertEqual(others, [])

    def test_every_machine_publishes_the_one_form(self):
        from .machine_project.counter import Counter, Stateless
        from .machine_project.motors import SwitchMotor
        from .machine_project.parts import Dial
        from .machine_project.plays import BoundedTrain

        for node_class in (Counter, Stateless, Dial, SwitchMotor,
                           BoundedTrain):
            with self.subTest(node_class.__name__):
                document = self.published(node_class)
                self.assertEqual(document['version'], 18)
                self.assertLessEqual(set(document), {
                    'format', 'version', 'drivers', 'states',
                    'instructions', 'controls', 'layers', 'bindings',
                    'machine', 'places', 'app', 'root'})
                self.assertEqual(list(document['machine']), self.KEYS)
                self.assertEqual(document['machine']['clock'], 'time')
                self.assertIn('states', document)
                self.assertLess(list(document).index('machine'),
                                list(document).index('root'))

    def test_a_machine_with_no_state_publishes_no_commit(self):
        from .machine_project.counter import Stateless

        block = self.published(Stateless)['machine']
        self.assertEqual(block['commits'], [])
        self.assertEqual(block['rates'], [])
        self.assertEqual(block['plays'], [])
        self.assertEqual(self.published(Stateless)['states'], {})

    def test_every_relative_instruction_is_published_on_every_machine(self):
        """A document is the one form, so nothing is left out for an
        older consumer."""
        from .machine_project.counter import Stateless
        from machinome.simulation import Driver, Instruction
        from machinome.node.assembly import AssemblyNode
        from .machine_project.parts import Dial

        class Relative(AssemblyNode):
            crank = Driver(default=0.0)
            dial = Dial()
            crank.drives(dial.turn)
            instructions = {'Advance': Instruction(by={'crank': 90.0},
                                                 duration=1.0)}

        table = self.published(Relative)['instructions']
        self.assertEqual(table, {'Advance': {'by': {'crank': 90.0},
                                             'duration': 1.0}})
        self.assertEqual(self.published(Stateless)['instructions'], {})

    def test_a_machine_with_no_motor_names_no_clock(self):
        from .machine_project.counter import Counter

        document = self.published(Counter)
        bindings = _bindings(document)
        for path, names in _tree_reads(document['root'], bindings).items():
            self.assertNotIn('time', names, path)
        for entry in document.get('bindings', ()):
            self.assertNotIn('time', _names(entry['expression'], {}))
        self.assertNotIn('$t', json.dumps(document))

    def test_a_switched_motor_publishes_its_rate(self):
        from .machine_project.motors import SwitchMotor

        document = self.published(SwitchMotor)
        bindings = _bindings(document)
        rate, = document['machine']['rates']
        self.assertEqual(list(rate), ['sources', 'coordinate', 'position',
                                      'rate', 'memory', 'travel',
                                      'switches', 'shapes', 'description',
                                      'stated_by'])
        self.assertEqual(rate['sources'], ['current'])
        self.assertEqual(rate['coordinate'], 'shaft.turn')
        self.assertIsNone(rate['position'])
        self.assertEqual(_names(rate['rate'], bindings), {'current'})
        memory = rate['memory']
        self.assertEqual(list(memory), ['carried', 'since', 'rate',
                                        'branches'])
        ids = [memory['carried'], memory['since'], memory['rate']]
        self.assertEqual(memory['branches'], [])
        for identifier in ids:
            self.assertNotIn(identifier, document['drivers'])
            self.assertNotIn(identifier, document['states'])
        self.assertEqual(_names(rate['travel'], bindings),
                         set(ids) | {'time', 'current'})
        self.assertEqual(rate['switches'], [])
        self.assertEqual(rate['shapes'], {'current': 'affine'})
        self.assertIn(rate['travel'], bindings)
        reads = _tree_reads(document['root'], bindings)
        self.assertEqual(reads['shaft'], set(ids) | {'time', 'current'})
        self.assertNotIn('$t', json.dumps(document))

    def test_a_position_and_a_rate_on_one_relation(self):
        from .machine_project.motors import MarbleCrank

        document = self.published(MarbleCrank)
        bindings = _bindings(document)
        rate, = document['machine']['rates']
        self.assertEqual(rate['sources'], ['angle', 'running'])
        self.assertEqual(_names(rate['position'], bindings), {'angle'})
        memory = rate['memory']
        # `45 * (running > 0.5)`: the switch stands as its branch.
        self.assertEqual(_names(rate['rate'], bindings),
                         set(memory['branches']))
        switch, = rate['switches']
        self.assertEqual(_names(switch['level'], bindings), {'running'})
        self.assertEqual(switch['shapes'], {'running': 'affine'})
        self.assertIn(rate['travel'], bindings)
        self.assertEqual(
            _tree_reads(document['root'], bindings)['crank'],
            {'angle', 'time', memory['carried'], memory['since'],
             memory['rate'], *memory['branches']})

    def test_a_rate_switching_on_its_own_part_publishes_its_switch(self):
        from .machine_project.motors import Astrarium

        document = self.published(Astrarium)
        bindings = _bindings(document)
        rate, = document['machine']['rates']
        self.assertEqual(rate['sources'], ['enabled', 'wind', 'shaft.turn'])
        self.assertEqual([switch['branch'] for switch in rate['switches']],
                         rate['memory']['branches'])
        enabled, ahead = rate['switches']
        self.assertEqual(list(ahead), ['primitive', 'level', 'branch',
                                       'shapes', 'written'])
        self.assertEqual(enabled['shapes'], {'enabled': 'affine'})
        # The switch on the part reads it where the motor stands.
        self.assertEqual(ahead['primitive'], '<')
        self.assertNotIn('shaft.turn', _names(ahead['level'], bindings))
        self.assertEqual(ahead['shapes'], {'time': 'affine',
                                           'wind': 'affine'})
        self.assertEqual(_names(rate['rate'], bindings),
                         set(rate['memory']['branches']))
        # A rate whose every input stands as a switch has no shape.
        self.assertEqual(rate['shapes'], {})

    def test_a_commit_reads_a_motors_part_where_the_motor_stands(self):
        """A commit names the part among its sources by its qualified
        id, and every expression it publishes reads the part through
        where the motor stands: no expression names the part."""
        from machinome.math import floor
        from machinome.node.assembly import AssemblyNode
        from machinome.simulation import Driver, State

        from .machine_project.parts import Dial

        class Reading(AssemblyNode):
            on = Driver(default=0.0, range=(0, 1))
            last = State(default=0.0)
            shaft = Dial()
            on.drives(shaft.turn, rate=90)
            (shaft.turn & last).commits(
                last, at=lambda s, t: lambda angle, last: floor(angle / 360),
                law=lambda s, t: lambda angle, last: angle)

        document = self.published(Reading)
        bindings = _bindings(document)
        commit, = document['machine']['commits']
        self.assertEqual(commit['sources'], ['shaft.turn', 'last'])
        memory = document['machine']['rates'][0]['memory']
        for expression in [commit['at']['level']] + commit['law']:
            names = _names(expression, bindings)
            self.assertNotIn('shaft.turn', names)
            self.assertIn(memory['carried'], names)

    def test_a_chain_of_plays_publishes_each_link(self):
        from .machine_project.plays import BoundedTrain

        document = self.published(BoundedTrain)
        bindings = _bindings(document)
        first, second = document['machine']['plays']
        self.assertEqual(list(first), ['source', 'follower', 'low', 'high',
                                       'held', 'rest', 'description',
                                       'stated_by'])
        self.assertEqual((first['source'], first['follower']),
                         ('x', 'y.turn'))
        self.assertEqual((second['source'], second['follower']),
                         ('y.turn', 'z.turn'))
        self.assertEqual((first['low'], first['high']), (-10.0, 10.0))
        for play in (first, second):
            self.assertNotIn(play['held'], document['drivers'])
            self.assertNotIn(play['held'], document['states'])
        reads = _tree_reads(document['root'], bindings)
        self.assertEqual(reads['y'], {'x', first['held']})
        self.assertEqual(reads['z'], {'x', first['held'], second['held']})

    def test_a_play_publishes_where_its_follower_rests(self):
        """`rest` is where the follower stands where the machine is
        built, where the engine starts `held`: the model's own value,
        which no other key of the document carries."""
        from .machine_project.plays import BoundedTrain, wheel_pack

        for node, rest in ((wheel_pack(initial=5.0), 5.0),
                           (BoundedTrain(), 0.0)):
            with self.subTest(type(node).__name__):
                plays = self.published(lambda: node)['machine']['plays']
                bank = Sim(node).snapshot().values
                self.assertTrue(plays)
                for play in plays:
                    self.assertEqual(play['rest'], rest)
                    self.assertEqual(play['rest'], bank[play['held']])

    def test_a_rate_and_a_play_are_named_as_the_engine_refuses_them(self):
        """A `rates` entry and a `plays` entry publish the relation as
        written and the class that stated it, as a commit does; a switch
        publishes itself as written: what the engine's refusals name."""
        from machinome.simulation import MachineError
        from machinome.simulation.solving import TooManyEvents

        from .machine_project.motors import Astrarium, ProductRate
        from .machine_project.plays import PlayTrain

        rate, = self.published(Astrarium)['machine']['rates']
        self.assertEqual(rate['description'],
                         '(enabled, wind, shaft.turn) drives shaft.turn')
        self.assertEqual(rate['stated_by'], 'Astrarium')
        self.assertEqual([switch['written'] for switch in rate['switches']],
                         ['(enabled > 0.5)', '((shaft.turn - wind) < 10)'])
        sim = Sim(Astrarium())
        sim.run(20)
        sim.signal('wind', to=2, duration=4)
        with self.assertRaises(TooManyEvents) as caught:
            sim.run(4)
        self.assertIn(f"the rate of {rate['description']} would switch at "
                      f"{rate['switches'][1]['written']} ",
                      str(caught.exception))

        product, = self.published(ProductRate)['machine']['rates']
        self.assertEqual(product['stated_by'], 'ProductRate')
        sim = Sim(ProductRate())
        sim.signal('key', to=0, duration=1)
        with self.assertRaises(MachineError) as caught:
            sim.signal('throttle', to=2, duration=1)
        self.assertTrue(str(caught.exception).startswith(
            f"{product['description']}: its rate "), str(caught.exception))

        first, second = self.published(PlayTrain)['machine']['plays']
        self.assertEqual(first['description'], '(x, y.turn) drives y.turn')
        self.assertEqual(second['description'],
                         '(y.turn, z.turn) drives z.turn')
        self.assertEqual({first['stated_by'], second['stated_by']},
                         {'PlayTrain'})
        with self.assertRaises(MachineError) as caught:
            Sim(PlayTrain(), state={'x': 100.0})
        self.assertTrue(str(caught.exception).startswith(
            f"{first['description']}: its source 'x' stands at 100.0"),
            str(caught.exception))

    def test_every_name_the_document_reads_is_declared(self):
        from .machine_project.motors import MarbleCrank, Train
        from .machine_project.plays import BoundedTrain

        for node_class in (MarbleCrank, Train, BoundedTrain):
            with self.subTest(node_class.__name__):
                document = self.published(node_class)
                block = document['machine']
                memory = {play['held'] for play in block['plays']}
                for rate in block['rates']:
                    entry = rate['memory']
                    memory |= {entry['carried'], entry['since'],
                               entry['rate'], *entry['branches']}
                declared = (set(document['drivers'])
                            | set(document['states']) | memory | {'time'})
                bindings = _bindings(document)
                for path, names in _tree_reads(document['root'],
                                               bindings).items():
                    self.assertLessEqual(names, declared, path)

    def test_a_control_publishes_its_coordinates_unit_and_domain(self):
        from .machine_project.controls import Columns, Selector

        for node_class, domain in ((Columns, 'rotational'),
                                   (Selector, 'translational')):
            with self.subTest(node_class.__name__):
                table = self.published(node_class)['controls']
                for entry in table.values():
                    self.assertEqual(
                        list(entry)[:7 if entry['kind'] == 'button' else 8][-2:],
                        ['unit', 'domain'])
                    self.assertIn(entry['domain'],
                                  ('rotational', 'translational'))
                self.assertIn(domain, {entry['domain']
                                       for entry in table.values()})
