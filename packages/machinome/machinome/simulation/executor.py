# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The executor: signals and runs, solved event by event.

A machine has a few retained values, closed-form positions between
events, and a commit of the retained values at each event. The
originating project is `projects/Calculators/Curta-Type-I-3x`, whose
crank is off rest only while its interlocks hold everything else still,
so nothing about its state changes except at the end of a stroke (the
requirement note archived under `workflow/archive/` on 17 September
2026).

This module is a CONSUMER of the locator in `solving`, which the running
executor uses too, and adds no second one. `JumpPlan._solved` solves an affine level by one division;
`_KinkCuts` cuts a kinked one at its own breakpoints and solves each
sub-interval; `_shape_of` classifies; `far_side_of` walks the landing in
float ordinal space; `_branch_of` reads a branch. Nothing here bisects,
samples or compares a value to a surface, and **no tolerance is
introduced at all**: every crossing is SOLVED, so
two relations fire at one event exactly when their far-side landings are
the same float.

Three things follow from that and are worth stating before the code:

- **Only RISING steps fire.** The requirement note assumed both edges
  fire and the law neutralises the falling one; the project spike
  measured that false -- with `at = floor(crank / 360)` and no pawl,
  dragging the crank backwards commits a SECOND addition, 9 to 18. A
  mechanism that commits on the other edge negates its own level,
  `floor(-crank / 360)`, which is exact and needs no keyword.
- **A commit is evaluated at ONE POINT and never integrated**, so
  `floor` means `floor`, `%` means `%`, and a law made entirely of jumps
  is a perfectly good commit -- the asymmetry ADR-109 drew between a law
  and a bound, for the same reason.
- **A request costs no pose.** `at` and `law` read only banked values,
  so nothing between locating an event and committing it touches the
  tree; the tree is bound ONCE, at the end of the request.
"""

import hashlib
import math
from collections import deque
from contextlib import contextmanager
from functools import cached_property
from numbers import Real

from machinome.expression_graph import (ExpressionNode, GraphValue, as_node,
                                        free_names, postorder, symbol,
                                        symbolic)
from machinome.motion.ports import CLOCK_NAME, machine_marking
from machinome.node.qualified import (driver_id, drive_tree, instance_path)
from machinome.units.label import _published

from .solving import (JumpPlan, TooManyEvents, _CROSSING_TOLERANCE,
                      _KinkCuts, _MAX_CROSSINGS, _Jump, _along,
                      _argument_graph, _branch_of, _deduplicated,
                      _on_surface, _placeholder_prefix, _plan_of,
                      _published_plan, _shape_of, checked_expression,
                      far_side_of)
from .refusals import named_signal_words
from .solving import MachineError, _is_jump, _refuse_a_jump_in_a_side


#: The jump primitives an EVENT may be stated with. `%` is deliberately
#: absent: `a % b` is not integer valued, so it is not a level whose
#: steps are events, and the note's "integer-valued expression" is not a
#: structural property the framework can check without sampling.
_EVENT_CALLS = ('floor', 'ceil', 'sign')
_EVENT_OPERATORS = ('<', '<=', '>', '>=', '==', '!=')

#: How many crossings of a relation's level the next event is first
#: looked for among, the first the path meets; where none of them is the
#: event and more lie beyond, eight times as many. The answer is the
#: same whatever the number: it only keeps locating the next event from
#: costing more the longer the path.
_FIRST = 8


#: How many times the executor has been entered in this process.
#: The guard behind "a stateless model pays nothing" is structural -- no
#: path of it is entered for a tree a producer publishes with no state --
#: and this counter is how a test asserts it rather than hoping for it.
_ENTERED = 0


def entered():
    """How many times a path of the executor has run."""
    return _ENTERED


def _enter():
    global _ENTERED
    _ENTERED += 1


#: The work this executor does, counted while a test holds a counting
#: context open, and `None` otherwise. Every name counts work that does
#: not depend on the machine the code runs on, so the cost of the engine
#: is pinned by exact numbers: requests and runs, events, commits,
#: relations examined for an event, calls to a relation's locator,
#: evaluations of an event level (two for each solve, which evaluates
#: the level at both ends of a stretch), solves, the square roots of a
#: level of degree two, kink cuts, bound clips, evaluations of a bound
#: level, poses, and nodes of the published tree visited to find which
#: inputs its parts' positions read. Off, each counted site costs one
#: global read.
_COUNTS = None

_COUNTERS = ('requests', 'events', 'commits', 'relations_examined',
             'next_event_calls', 'level_evaluations', 'solves',
             'quadratic_solves', 'kink_cut_calls', 'bound_clips',
             'bound_evaluations', 'poses', 'position_nodes')


@contextmanager
def _counting():
    """Count this executor's work while the context is open, into the
    dict it yields, every counter present from zero. Private: a test
    seam, imported by no public module."""
    global _COUNTS
    previous = _COUNTS
    _COUNTS = dict.fromkeys(_COUNTERS, 0)
    try:
        yield _COUNTS
    finally:
        _COUNTS = previous


def _count(key, n=1):
    _COUNTS[key] += n


##############################################
# One compiled committing relation

class _RequestSteps(dict):
    """An admitted request keeps its exact endpoint when solving surfaces.

    The shared solver already accepts an ``along`` evaluator. Interior
    arithmetic stays the ordinary affine path; only its terminal reading
    uses the target the request actually admitted, rather than reconstructing
    it by subtraction and addition.
    """

    def __init__(self, steps, input_id, endpoint):
        super().__init__(steps)
        self.input_id = input_id
        self.endpoint = endpoint

    def along(self, start, fraction):
        values = {name: start[name] + self[name] * fraction for name in start}
        if fraction == 1.0:
            values[self.input_id] = self.endpoint
        return values


class _JointSteps(dict):
    """`_RequestSteps` for a piece along which several names move: at
    the piece's end every one of them reads its end value verbatim."""

    def __init__(self, steps, final):
        super().__init__(steps)
        self.final = final

    def along(self, start, fraction):
        values = {name: start[name] + self[name] * fraction for name in start}
        if fraction == 1.0:
            values.update(self.final)
        return values


class Committing:
    """One committing relation, compiled against one tree.

    Holds the qualified ids its sources and targets are addressed by, the
    two callables the project wrote, and -- per DRIVER a request could
    move -- the `_Jump` whose level this relation's events are located
    on. The jump is built ONCE, here, because `_KinkCuts` compiles a
    graph and a request must cost no compile.

    A source that is a part a motor moves is read through where the part
    stands -- its closed form over the bank, the motor's memory and the
    clock -- so the level is located over `read_ids`, the bank ids that
    closed form reads, and `rated` names the inputs it reads only through
    a motor's rate, which cannot move it while the clock stands.
    """

    #: Whether a change of branch EITHER way is an event: the
    #: simulation's own captures, never a project's relation.
    either = False
    #: The motor a capture belongs to, and None for a project's relation.
    motor = None

    def __init__(self, record, source_ids, target_ids, primitive, level,
                 jumps, at, law, law_graphs=()):
        self.record = record
        self.source_ids = tuple(source_ids)
        self.target_ids = tuple(target_ids)
        self.primitive = primitive
        self.level = level
        self.jumps = jumps
        self.at = at
        self.law = law
        #: The law applied ONCE to a symbolic token per source, one
        #: graph per target in written order: what `_checked_law` has
        #: always built to check the shape, RETAINED rather than thrown
        #: away, because it is what a version 8 document publishes. A
        #: target whose law returns a plain number holds that number
        #: here.
        self.law_graphs = tuple(law_graphs)
        self.described = record.described()
        #: Per SET of names moving together on a piece, the jump this
        #: relation's level is located on there, classified once.
        self.joints = {}
        #: What a message from the shared locator calls the thing being
        #: moved. An event lands the INPUT, not a coordinate, so
        #: this names the input the request is on; it is set per request.
        self.coordinate = ', '.join(self.target_ids)
        self.read_ids = self.source_ids
        #: Per source that is a motor's part, or whose place is reckoned
        #: from one, the motor.
        self.parts = {}
        #: Per source that is a part the tree's own laws place, where it
        #: stands: an expression over the bank and the motors' parts, as
        #: a graph and as a value.
        self.placed = {}
        self.rated = frozenset()
        #: The level as the relation states it, before any motor's part
        #: is read through where it stands: what a message shows.
        self.shown = level

    def __repr__(self):
        return f'<committing {self.described}>'

    ##############################################
    # Locating

    def moves_with(self, input_id):
        """Whether this relation's level can move when `input_id`
        does."""
        return input_id in self.jumps

    def next_event(self, bank, input_id, start, delta, endpoint):
        """The earliest RISING crossing of this relation's level on the
        straight path from `start` to the admitted `endpoint`, as
        `(fraction, landing)`, or None.

        `fraction` is the fraction of THIS path, which the caller
        rescales to the whole request; `landing` is the nearest
        representable value of the input on the FAR side of the surface,
        and it is the value the event both reads and resumes from, so no
        event can fire twice.
        """
        if _COUNTS is not None:
            _count('next_event_calls')
        jump = self.jumps.get(input_id)
        if jump is None or delta == 0.0:
            return None
        standing = {identifier: bank[identifier]
                    for identifier in self.read_ids}
        standing[input_id] = start
        steps = {identifier: 0.0 for identifier in self.read_ids}
        steps[input_id] = delta
        steps = _RequestSteps(steps, input_id, endpoint)
        first = _FIRST
        while True:
            found, complete = self._located(jump, standing, steps, first)
            event = self._first_rising(jump, standing, steps, input_id,
                                       start, delta, endpoint, found)
            if event is not None or complete:
                return event
            first *= _FIRST

    def _first_rising(self, jump, standing, steps, input_id, start, delta,
                      endpoint, found):
        """`next_event` over the crossings `found`, the first ones the
        path meets, in path order."""
        if not found:
            return None
        edges = [0.0] + [where for where, _level in found] + [1.0]

        def level_at(value):
            if _COUNTS is not None:
                _count('level_evaluations')
            values = dict(standing)
            values[input_id] = value
            return jump.argument.evaluate(values)

        def branch_at(value):
            return _branch_of(jump, level_at(value))

        direction = math.copysign(1.0, delta)
        scale = max(abs(start), abs(endpoint))
        for index, (where, level) in enumerate(found):
            if where == 0.0:
                # The path BEGINS on this surface, so there is no piece
                # behind it to read a branch from: the branch the
                # request stands in is read AT THE START, and the far
                # side is asked for at the NEXT REPRESENTABLE VALUE the
                # path reaches. Where it differs, the landing is that
                # value and the surface is this request's first event
                # (closure 1). Where it reads the same branch, either
                # the machine already stands on the far side -- a
                # request resuming from its own landing -- and the
                # surface is not this request's, or the level's own
                # arithmetic rounds that value back onto the surface,
                # and the far side lies further along: which of the two
                # is read where the path comes to its next crossing, or
                # to its end.
                before = branch_at(start)
                if branch_at(math.nextafter(
                        start, math.copysign(math.inf, delta))) == before:
                    if not self._may_leave(jump, level, before):
                        continue
                    further = (
                        branch_at(endpoint) if index + 1 == len(found)
                        else _branch_of(jump, self._level_at(
                            jump, standing, steps, edges[index + 2] / 2.0)))
                    if further == before:
                        continue
            elif index == 0:
                # The piece before the first crossing opens where the
                # path RESUMED, so its branch is read there and nowhere
                # between: a crossing a few ulps past the start puts
                # every point between them on the far side, the step
                # would read as not rising, and the event would be lost.
                before = branch_at(start)
            else:
                before = _branch_of(jump, self._level_at(
                    jump, standing, steps, (edges[index] + where) / 2.0))
            landing = far_side_of(
                branch_at, before, (endpoint if where == 1.0
                                    else start + delta * where), direction,
                lambda: _unlanded(self, jump), scale=scale)
            if direction * (landing - endpoint) > 0.0:
                # The landing lies BEYOND this request's endpoint, which
                # a STRICT comparison reached exactly does: the crossing
                # belongs to the request whose PATH CONTAINS its
                # landing, and that is the next one, which begins on
                # this surface and takes it at fraction zero.
                continue
            # RISING is read from the branch the path came from and the
            # branch AT THE LANDING -- which is the nearest point of the
            # piece the path is going into, and the only reading
            # available where the crossing is the request's own endpoint
            # (design section 6).
            after = branch_at(landing)
            if after > before or (self.either and after != before):
                return where, landing
        return None

    def _may_leave(self, jump, level, branch):
        """Whether an event can fire where a path leaves the surface at
        `level`, on which it reads `branch`: whether a value of the level
        beside it reads a higher branch, or any other where a change
        either way fires. The level is not evaluated: a `floor` or a
        `>=` already reads its highest branch on the surface, and leaving
        it raises nothing."""
        return any(
            beside > branch or (self.either and beside != branch)
            for beside in (_branch_of(jump, math.nextafter(level, far))
                           for far in (-math.inf, math.inf)))

    def joint(self, names):
        """This relation's jump along a piece on which every name of
        `names` moves, two or more of them, the clock possibly among
        them: classified structurally once per set and kept.

        The classification per input substitutes every other source by
        a constant, so a level affine in each name alone (`a * b`) is
        admitted there and is of degree two along a piece on which both
        move: its surfaces are solved by one square root per monotone
        stretch (`quadratic`). A level of higher degree, or curved
        otherwise, is None, and the signal that would move its names
        together is refused: an event is solved and never searched.
        """
        key = frozenset(names)
        if key not in self.joints:
            shape = _shape_of(_standing_except_all(self.level, key))
            if shape is None and _degree(self.level, key) == 2:
                shape = 'quadratic'
            self.joints[key] = None if shape is None else _Jump(
                self.primitive, '$j0', GraphValue(self.level), shape)
        return self.joints[key]

    def next_event_joint(self, bank, first, point, end, names):
        """The earliest RISING crossing of this relation's level on the
        rest of one straight piece of a run, from `point` to `end`,
        along which every name of `names` moves -- two or more, the
        clock among them when the piece has duration.

        Landed in the CLOCK, the one parameter every moving name is a
        function of: the nearest representable instant on the far side,
        every name read at that instant at its fraction of the piece
        from the piece's own `first` point, and never behind `point`
        (`_onward`). Returns `(fraction, instant)`, or None.
        """
        if _COUNTS is not None:
            _count('next_event_calls')
        jump = self.joint(names)
        standing = {identifier: bank[identifier]
                    for identifier in self.read_ids}
        steps = {identifier: 0.0 for identifier in self.read_ids}
        final = {}
        for name in names:
            standing[name] = point[name]
            steps[name] = end[name] - point[name]
            final[name] = end[name]
        steps = _JointSteps(steps, final)
        count = _FIRST
        while True:
            found, complete = self._located(jump, standing, steps, count)
            event = self._first_rising_joint(jump, standing, steps, first,
                                             point, end, names, found)
            if event is not None or complete:
                return event
            count *= _FIRST

    def _first_rising_joint(self, jump, standing, steps, first, point, end,
                            names, found):
        """`next_event_joint` over the crossings `found`, the first ones
        the piece meets, in path order."""
        if not found:
            return None
        start, stop = point[CLOCK_NAME], end[CLOCK_NAME]
        edges = [0.0] + [where for where, _level in found] + [1.0]

        def evaluated(values):
            if _COUNTS is not None:
                _count('level_evaluations')
            return _branch_of(jump, jump.argument.evaluate(values))

        def branch_at(instant):
            values = dict(standing)
            at = _at_instant(first, end, instant)
            if instant <= stop:
                # Beyond the end the walk reads the line on, to find what
                # lies there; no landing is taken there.
                at = _onward(at, point, end)
            for name in names:
                values[name] = at[name]
            return evaluated(values)

        for index, (where, level) in enumerate(found):
            if where == 0.0:
                # The piece resumes ON this surface: the branch it stands
                # in is read where it resumed, and the far side asked for
                # at the next representable instant (closure 1), or
                # further along where that one still rounds onto the
                # surface, as in `_first_rising`.
                before = evaluated(standing)
                if branch_at(math.nextafter(start, math.inf)) == before:
                    if not self._may_leave(jump, level, before):
                        continue
                    further = (
                        branch_at(stop) if index + 1 == len(found)
                        else _branch_of(jump, self._level_at(
                            jump, standing, steps, edges[index + 2] / 2.0)))
                    if further == before:
                        continue
            elif index == 0:
                # The branch before the first crossing is read where the
                # piece resumed, and nowhere between there and it.
                before = evaluated(standing)
            else:
                before = _branch_of(jump, self._level_at(
                    jump, standing, steps, (edges[index] + where) / 2.0))
            star = stop if where == 1.0 else start + (stop - start) * where
            landing = far_side_of(branch_at, before, star, 1.0,
                                  lambda: _unlanded(self, jump),
                                  scale=max(abs(start), abs(stop)))
            if landing > stop:
                # A strict surface reached exactly at the piece's end
                # belongs to the motion that carries past it.
                continue
            after = branch_at(landing)
            if after > before or (self.either and after != before):
                return where, landing
        return None

    def _located(self, jump, standing, steps, first):
        """The first crossings of this relation's level on the path, in
        path order -- at least `first` of them where there are -- and
        whether every crossing of the path is among them:
        `(found, complete)`. Each is solved exactly as it is among all of
        them, so how many lie beyond changes nothing that is found, and
        locating the next event costs the same however long the path.

        BOTH ends are taken: a request that ends exactly ON a surface
        has reached it -- `move('crank', by=360)` with `at =
        floor(crank / 360)` IS one stroke -- and a request that BEGINS
        on one has reached it too when its far side lies ahead. Which
        of the two requests a surface belongs to is decided by the
        LANDING and not here: `next_event` keeps the crossing whose
        landing its own path contains, so a request resuming from its
        own landing takes nothing and a STRICT surface reached exactly
        at an endpoint is left for the request that begins on it
        (the fraction reading ADR-125 stated lost that event
        entirely).

        `_solved` excludes a piece's left end, which is right for an
        interior breakpoint -- the sub-piece before it reached that
        surface -- so the path's OWN opening surface is added here,
        read with `_on_surface` off the level the path starts at.
        """
        plan = JumpPlan(None, (jump,))
        inner = {}
        if jump.shape == 'kinked' and jump.kinks:
            def at(fraction):
                return _along(standing, steps, fraction)

            breaks = jump.kinks.between(at, 0.0, 1.0)
            edges = (0.0,) + breaks + (1.0,)
            if _COUNTS is not None:
                _count('kink_cut_calls')
            found = []
            complete = True
            for low, high in zip(edges, edges[1:]):
                if _COUNTS is not None:
                    _count('solves')
                    _count('level_evaluations', 2)
                some, whole = plan._solved(
                    jump, standing, steps, inner, low, high,
                    self.described, self.coordinate, closed=True,
                    first=first)
                if complete:
                    # What lies past a stretch whose surfaces were not
                    # all taken is not among the first.
                    found.extend(some)
                    complete = whole
            found = _deduplicated(found)
        elif jump.shape == 'quadratic':
            if _COUNTS is not None:
                _count('solves')
            found, complete = _quadratic_crossings(
                jump, standing, steps, self.described, self.coordinate,
                first)
        else:
            if _COUNTS is not None:
                _count('solves')
                _count('level_evaluations', 2)
            found, complete = plan._solved(
                jump, standing, steps, inner, 0.0, 1.0, self.described,
                self.coordinate, closed=True, first=first)
        found = sorted(found, key=lambda entry: entry[0])
        opening = self._level_at(jump, standing, steps, 0.0)
        if _on_surface(jump, opening) and not (found and found[0][0] == 0.0):
            found.insert(0, (0.0, opening))
        return found, complete

    def _level_at(self, jump, standing, steps, fraction):
        if _COUNTS is not None:
            _count('level_evaluations')
        return jump.argument.evaluate(_along(standing, steps, fraction))

    ##############################################
    # Committing

    def commit(self, bank, input_id, landing):
        """This relation's targets and the values it writes at one
        event, read from the PRE-EVENT bank with the input at its
        landing.

        The callables are the project's own, called with the bank's
        NUMBERS positionally, in written order. No graph is walked and
        nothing is substituted: the symbolic inspection happened once,
        at construction.
        """
        if _COUNTS is not None:
            _count('commits')
        values = dict(bank)
        values[input_id] = landing
        for identifier, motor in self.parts.items():
            values[identifier] = motor.closed_value.evaluate(values)
        for identifier, (_graph, place) in self.placed.items():
            values[identifier] = place.evaluate(values)
        arguments = [values[identifier] for identifier in self.source_ids]
        returned = self.law(*arguments)
        if len(self.target_ids) == 1:
            returned = (returned,)
        else:
            returned = _checked_shape(self, returned)
        written = {}
        for identifier, declaration, value in zip(
                self.target_ids, self.targets, returned):
            if isinstance(value, (int, float)) and not math.isfinite(value):
                raise _not_a_value(self, identifier, value)
            written[identifier] = declaration.committed(value)
        return written


def _not_a_value(relation, identifier, value):
    """A commit that computed an infinity or a NaN.

    Judged BEFORE `State.committed` rounds, so an integer state refuses
    by the same message rather than by `round`'s own `OverflowError`,
    which names neither the relation nor the state. The REQUEST is
    refused whole and commits nothing, ADR-125's atomicity: a bank
    holding a non-finite value poses nothing, satisfies no bound and
    carries no later event.

    It is also the contract the DOCUMENT states. A document cannot
    express a raise, so the export requirement "A published commit says
    what it reads, writes and fires on" has a consumer that computes a
    non-finite commit value refuse the request rather than bank it; the
    framework is the other runtime of that contract, and the two must
    refuse the same request (ADR-128, design section 16; follow-up of
    2026-09-17).
    """
    return MachineError(
        f'{relation.described}: the law {relation.law!r} computed '
        f"{value!r} for the state '{identifier}', which is not a value a "
        f'machine can stand at -- a bank holding it poses nothing, '
        f'satisfies no bound and carries no later event. The request '
        f'committed nothing: the bank and the tree stand as they were. A '
        f'consumer of the published document refuses such a commit for '
        f'the same reason, a document being unable to express a raise.')


def _checked_shape(relation, returned):
    length = None
    if not isinstance(returned, str):
        try:
            length = len(returned)
        except TypeError:
            length = None
    if length != len(relation.target_ids):
        raise MachineError(
            f'{relation.described}: the law {relation.law!r} returned '
            f'{returned!r} for {len(relation.target_ids)} targets '
            f'({", ".join(relation.target_ids)}), which is not a sequence '
            f'of exactly {len(relation.target_ids)} values. A value slot '
            f'accepts whatever is put into it, and a wrong-shaped return '
            f'would be a state nobody stated.')
    return returned


def _unlanded(relation, jump):
    from .solving import _unlanded as unlanded

    return unlanded(relation.described, relation.coordinate, jump)


def _two_answers(identifier, first, second, input_id, landing):
    """Two committing relations writing ONE state at ONE event.

    Several relations may write one state -- that is what a register
    digit written at a stroke end and again at a clearing reach needs --
    but at one landing there is one answer or none. The REQUEST is
    refused, naming the state, both relations and the landing, and it
    commits nothing: the class bodies are innocent, because a landing is
    not a fact a class body has (design section 3, amended 2026-09-17).
    """
    return MachineError(
        f"the state '{identifier}' is written by two committing "
        f'relations at ONE event -- {first.described} and '
        f'{second.described} both fire at {input_id} = {landing!r}. A '
        f'state may be written at several DIFFERENT events, and has one '
        f'answer at each: fold these two laws into one, or move one '
        f"event off the other's landing. The request committed nothing.")


##############################################
# Compiling a tree

def compile_machine(root, drivers, states, instructions, motors=(),
                    plays=()):
    """Every committing relation of `root`'s tree, compiled, with every
    refusal a TREE can state.

    `motors` and `plays` are the tree's compiled motors and plays: a
    relation reading where a part stands reads it through the laws that
    place it, down to the bank.

    A class body cannot see what the whole tree writes, nor what shape an
    `at` expression has once its sources are known, so the refusals here
    are the ones whose facts first exist at simulation construction.
    """
    _enter()
    records = _records_of(root)
    # Which states the tree writes AT ALL. Several relations may write
    # one state -- a register digit is written by the stroke that adds
    # to it and by the clearing reach that zeroes it, two events on two
    # inputs -- so this is a set and not a claim of ownership. Two
    # relations writing one state AT ONE LANDING is the conflict, and it
    # is judged by the request, which is the only place a landing exists
    # (design section 3, amended 2026-09-17).
    written = set()
    for _node, record in records:
        for target in record.targets:
            written.add(_identifier(root, target))
    for identifier in sorted(states):
        if identifier not in written:
            raise MachineError(
                f"the state '{identifier}' is declared and nothing writes "
                f'it: no committing relation of this tree names it as a '
                f'target. A state is written by the machine at an event, '
                f'so a state with no committing relation is a value that '
                f'could never change. State the commit, or declare a '
                f'Driver instead.')
    for name, (_node, path, instruction) in sorted(instructions.items()):
        named = (instruction.by if instruction.relative
                 else instruction.targets)
        if not named:
            # An instruction sends one signal on each driver it names,
            # together, over its duration; one naming none would send
            # nothing, a button that moves nothing. Refused HERE, where
            # the facts first exist, so no document can carry it.
            raise MachineError(
                f"the instruction '{name}' names no driver. An "
                f'instruction sends one signal on each driver it names, '
                f'together, over its duration, so one naming none would '
                f'send nothing. Name the drivers it moves.')
        for target in named:
            identifier = '.'.join(path + (target,))
            if identifier in states:
                raise MachineError(
                    f"the instruction '{name}' targets '{identifier}', "
                    f'which is a State. An instruction moves a DRIVER to '
                    f'a target over a duration, and a state is written by '
                    f'the machine at an event, never ramped to a value a '
                    f'declaration names.')
    parts = {motor.target: motor for motor in motors}
    places = _Places(root, set(drivers) | set(states), motors, plays)
    return tuple(_compiled(root, node, record, drivers, states, parts, places)
                 for node, record in records)


class _Places:
    """Where the parts of a tree stand, over the bank and the motors'
    parts, for the events that read them: composed by `_Chains`, the first
    time one asks."""

    def __init__(self, root, bank, motors, plays):
        self._root = root
        self._bank = bank
        self._motors = motors
        self._plays = plays
        self._chains = None

    def of(self, end, identifier, refuse):
        """Where the part `end` names stands, as a graph. Its remainders
        are the floored ones the pose computes (`_floored_remainder`)."""
        from machinome.motion.couplings import ResolvedEnd

        if self._chains is None:
            from .solving import qualified_coordinates

            self._chains = _Chains(
                self._root,
                self._bank | {play.held_id for play in self._plays},
                qualified_coordinates(self._root), self._plays,
                motors=self._motors)
        slot = ResolvedEnd(end.node, end.declaration, None).slot
        return _floored_remainder(self._chains.of_slot(
            slot, refuse, f"where '{identifier}' stands"))


def _records_of(root, node=None, found=None):
    """Every resolved committing relation in `root`'s tree, in tree
    order, each with the ASSEMBLY that states it -- which is what a
    published commit's `stated_by` names, so a consumer's refusal names
    what a reader can find in the model.

    Walked over `_rest_children`, the linked rest structure every
    qualified pass descends -- idempotent, and already built by the
    enumeration this construction just ran, so the walk discovers
    nothing and renders nothing.
    """
    from machinome.node.assembly import _rest_children

    if found is None:
        found = []
    node = root if node is None else node
    found.extend((node, record)
                 for record in node.__dict__.get('_commitments', ()))
    if getattr(node, '_states', None) is None:
        # A leaf holds no snapshot and no children of its own, and
        # cannot declare a state.
        return found
    for child in _rest_children(node):
        _records_of(root, child, found)
    return found


def _identifier(root, end):
    """The qualified id one end of a committing relation is addressed
    by: the same rule, and the same function, a driver's id follows."""
    return driver_id(instance_path(end.node, root), end.name)


def _compiled(root, stated_by, record, drivers, states, motors, places):
    """One committing relation, compiled: its ids, its event level,
    its two callables and the assembly class that stated it."""
    source_ids = tuple(_identifier(root, end) for end in record.sources)
    target_ids = tuple(_identifier(root, end) for end in record.targets)

    def refuse(detail):
        raise MachineError(f'{record.described()}: {detail}')

    placed = {}
    for identifier, end in zip(source_ids, record.sources):
        # A part a motor moves is read through where the motor carries
        # it, and any other through the laws that place it.
        if not (identifier in motors or identifier in drivers
                or identifier in states):
            graph = places.of(end, identifier, refuse)
            placed[identifier] = (graph, GraphValue(graph))
    tokens = [symbol(identifier) for identifier in source_ids]
    primitive, level = _event_level(record, tokens, refuse)
    law, law_graphs = _checked_law(record, tokens, target_ids, refuse)
    shown = level
    read_ids, rated = source_ids, frozenset()
    if placed:
        level = _substituted(as_node(level), {
            identifier: graph for identifier, (graph, _value)
            in placed.items()})
        read_ids = tuple(sorted(
            {identifier for identifier in source_ids
             if identifier not in placed} | free_names(level)))
    named = set(read_ids).union(source_ids, *(
        free_names(graph) for graph, _value in placed.values()))
    parts = {identifier: motor for identifier, motor in motors.items()
             if identifier in named}
    if parts:
        level, read_ids, rated = _through_motors(level, read_ids, parts,
                                                 drivers, refuse)
    jumps = {}
    for identifier in read_ids:
        if identifier not in drivers and not (
                parts and identifier == CLOCK_NAME):
            # Only a DRIVER -- or the CLOCK, through a part a motor moves
            # -- moves along a run's path; a state is constant between
            # events, which is exactly why a level that reads its own
            # target is simple here (design section 8).
            continue
        shape = _shape_of(_standing_except(level, identifier))
        if shape is None:
            refuse(f"its event level curves as '{identifier}' moves: "
                   f'{_curving(level, identifier)}.'
                   f'{_standing_where(placed, {identifier})} An event is '
                   f'SOLVED and never searched, so an event level must '
                   f'be affine in the moving driver, or kinked by abs, '
                   f'min or max over quantities that are. Restate the '
                   f'event on a level the driver enters linearly.')
        jumps[identifier] = _Jump(primitive, '$j0', GraphValue(level), shape)
    if not jumps:
        # Every source a state. A state is constant between events, so
        # nothing a request can move enters this level: it would never
        # cross anything, never fire, and sit in the model silently
        # doing nothing. Refused by name rather than left inert
        # (design section 5, added 2026-09-17).
        if placed:
            refuse(f'its event level reads '
                   f'{", ".join(repr(identifier) for identifier in placed)}'
                   f', and nothing a signal moves reaches it: a part no '
                   f'input moves stands where it is between events. An '
                   f'event is located on the motion of a DRIVER, so read a '
                   f'part an input moves, or the input.')
        refuse("its event level moves with no declared driver: its "
               f"sources are {', '.join(source_ids)}, and every one of "
               f'them is a state, which is constant between events. An '
               f'event is located on the motion of a DRIVER, so name the '
               f'input whose motion reaches this event among the '
               f'sources.')
    relation = Committing(record, source_ids, target_ids, primitive, level,
                          jumps, record.at, law, law_graphs)
    relation.targets = tuple(states[identifier]
                             for identifier in target_ids)
    relation.stated_by = type(stated_by).__name__
    relation.read_ids = read_ids
    relation.parts = parts
    relation.placed = placed
    relation.rated = rated
    relation.shown = shown
    return relation


def _standing_where(placed, names):
    """Where an event level reads moving names through the place of a
    part, the sentence that says so."""
    found = ''
    for identifier, (graph, _value) in placed.items():
        if free_names(graph) & names:
            text = _text(graph)
            if len(text) > 240:
                text = text[:240] + '...'
            found += (f" It reads '{identifier}', which its laws place at "
                      f'{text}.')
    return found


def _through_motors(level, source_ids, parts, drivers, refuse):
    """`level` read through where every motor's part among its sources
    stands, the bank ids it then reads, and the inputs it reads only
    through a motor's rate.

    A rate curved in an input is refused here: an event reading the part
    is located on its level, and a level curved in a moving input is
    searched, never solved."""
    for identifier, motor in parts.items():
        motor.readable(refuse)
    substituted, rated = _rated(level, parts, drivers)
    names = free_names(substituted)
    read_ids = tuple(sorted({identifier for identifier in source_ids
                             if identifier not in parts} | names))
    return substituted, read_ids, rated


def _through(relation, names):
    """Where an event level reads moving names through a motor's part,
    the sentence that says so."""
    found = [motor for motor in relation.parts.values()
             if motor.reads & names]
    where = _standing_where(relation.placed, names)
    if not found:
        return where
    return where + ' ' + ' '.join(
        f"It reads '{motor.target}', which the motor {motor.described} "
        f'moves at a rate reading {", ".join(sorted(motor.reads & names))}, '
        f'which would glide.'
        for motor in found)


def _rated(level, parts, drivers):
    """`level` read through where the parts of `parts` stand, and the
    inputs it then reads only through a motor's rate: those move it only
    as the clock runs, multiplied by the time since the last capture."""
    substituted = _substituted(as_node(level), {
        identifier: motor.closed for identifier, motor in parts.items()})
    direct = free_names(_substituted(as_node(level), {
        identifier: (_num(0.0) if motor.position is None
                     else motor.position)
        for identifier, motor in parts.items()}))
    return substituted, frozenset(
        name for name in free_names(substituted) - direct if name in drivers)


def _event_level(record, tokens, refuse):
    """`at`'s ONE jump node and its level quantity.

    `at` returns exactly one jump node -- `floor(x)`, `ceil(x)`,
    `sign(x)` or a comparison -- whose LEVEL QUANTITY and SURFACES are
    the ones the jump vocabulary already defines. "Integer valued" is not
    a structural property the framework can check, and checking it by
    sampling is exactly the search an event exists to avoid; one
    jump node IS checkable, and it gives the level and the surfaces for
    free.
    """
    try:
        returned = record.at(*tokens)
    except Exception as failure:
        refuse(f'the at= expression {record.at!r} cannot be applied to '
               f'symbols ({type(failure).__name__}: {failure}). An event '
               f'is an expression over its sources: it is applied once, '
               f'to a token per source, and the graph it builds is what '
               f'the solver locates crossings on. Write it with '
               f'machinome.math, whose primitives are symbolic.')
    if isinstance(returned, (bool, int, float)):
        refuse(f'the at= expression returned {returned!r}, which is a '
               f'number and not an event: one event is one surface '
               f'family, stated as one floor, ceil, sign or comparison '
               f'over the relation\'s sources.')
    root, jumps = checked_expression(returned, refuse, 'an event')
    ours = [node for node in jumps
            if (node.kind == 'call' and node.op in _EVENT_CALLS)
            or (node.kind == 'binop' and node.op in _EVENT_OPERATORS)]
    if len(jumps) != 1 or len(ours) != 1 or jumps[0] is not root:
        written = ', '.join(sorted({node.op for node in jumps})) or 'none'
        refuse(f'its at= is not ONE jump node: one event is one surface '
               f'family, and two are two committing relations. An event '
               f'is stated as floor(x), ceil(x), sign(x) or a comparison '
               f'a < b, and this expression is rooted at '
               f'{root.op or root.kind!r} over the jump primitives '
               f'[{written}]. A remainder a % b is not admitted either: '
               f'it is not integer valued, so its steps are not events.')
    return root.op, _argument_graph(root, {})


def _checked_law(record, tokens, target_ids, refuse):
    """`law`'s callable AND its graphs, with the expression checked
    exactly as a running law's is, and with ONE difference: no jump
    plan, no skeleton and no refusal of a law made entirely of jumps.

    A commit is evaluated at a POINT and never integrated, so every jump
    primitive in it means what it says and nothing is subtracted --
    `floor(crank / 360) % 10` is a digit, where under a run it states
    arithmetic rather than a mechanism (design section 7).

    The graph is walked ONCE, here, and never again to compute a value:
    the executor calls the project's own callable with the bank's
    numbers. Checking the shape now is what stops a project from writing
    a commit law the framework accepts and the document cycle cannot
    publish -- and RETAINING what the check built is the whole of what
    the simulation layer owes the document, because the graph is what a
    version 8 document carries.
    """
    try:
        returned = record.law(*tokens)
    except Exception as failure:
        refuse(f'the law {record.law!r} cannot be applied to symbols '
               f'({type(failure).__name__}: {failure}). A commit law is '
               f'an expression over its sources: it is applied once, to '
               f'a token per source, and the graph it builds is what the '
               f'document will carry.')
    length = None
    if not isinstance(returned, (str, bytes)):
        try:
            length = len(returned)
        except TypeError:
            length = None
    if len(target_ids) == 1:
        if length is not None:
            refuse(f'the law {record.law!r} returned {returned!r} for the '
                   f'ONE target {target_ids[0]}, which is a sequence of '
                   f'{length} values and not one value. A law returns one '
                   f'value for one target, and as many values as there '
                   f'are targets for several, in written order.')
        values = (returned,)
    else:
        if length != len(target_ids):
            refuse(f'the law {record.law!r} returned {returned!r} for '
                   f'{len(target_ids)} targets '
                   f'({", ".join(target_ids)}), which is not a sequence '
                   f'of exactly {len(target_ids)} values.')
        values = returned
    graphs = []
    for value in values:
        if isinstance(value, bool):
            refuse(f'the law returned {value!r}, which is neither a '
                   f'number nor an expression.')
        if isinstance(value, (int, float)):
            # A law returning a plain number: the commit writes that
            # value, so the graph is the literal and never an absence.
            graphs.append(float(value))
            continue
        root, _jumps = checked_expression(value, refuse, 'a commit law')
        graphs.append(root)
    return record.law, tuple(graphs)


def _standing_except(level, moving):
    """`_standing_except_all` for ONE moving name."""
    return _standing_except_all(level, (moving,))


def _standing_except_all(level, moving):
    """`level` with every free name not in `moving` replaced by a
    standing placeholder.

    `_shape_of` reads a `$`-prefixed name as a CONSTANT on the piece
    being cut, which is exactly what every other source is along a
    request path: only one driver moves. The substitution is structural
    and carries no number, so the classification cannot depend on what
    the bank happens to hold -- which is why it is decided ONCE, at
    construction, and never again.
    """
    from machinome.expression_graph import ExpressionNode, postorder

    level = as_node(level)
    replaced = {}
    for node in postorder([level]):
        if node.kind == 'name' and node.text not in moving:
            replaced[node] = ExpressionNode('name', text=f'$standing')
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(
                    node.kind, node.op, children, node.text)
    return replaced.get(level, level)


def _curving(level, moving):
    """How a curved level is described in its refusal: the primitives
    the moving driver passes through."""
    from machinome.expression_graph import postorder

    names = []
    for node in postorder([level]):
        if node.kind == 'call' or _is_jump(node):
            names.append(node.op)
        elif node.kind == 'binop' and node.op in ('*', '/', '^'):
            names.append(node.op)
    found = ', '.join(sorted(set(names))) or 'its arithmetic'
    return f"'{moving}' enters it through {found}"


##############################################
# Levels of degree two along a piece

def _degree(root, moving):
    """`root`'s structural polynomial degree in the names of `moving`,
    every other name a constant, or None where it is not a polynomial
    in them: a sum, a difference, a negation, a product and a division
    by a constant combine degrees; anything else over a moving name is
    not a polynomial."""
    degree = {}
    root = as_node(root)
    for node in postorder([root]):
        children = [degree[child] for child in node.children]
        if node.kind == 'num':
            found = 0
        elif node.kind == 'name':
            found = 1 if node.text in moving else 0
        elif any(child is None for child in children):
            found = None
        elif all(child == 0 for child in children):
            found = 0
        elif node.kind == 'unary' and node.op == '-':
            found = children[0]
        elif node.kind == 'binop' and node.op in ('+', '-'):
            found = max(children)
        elif node.kind == 'binop' and node.op == '*':
            found = children[0] + children[1]
        elif node.kind == 'binop' and node.op == '/' and children[1] == 0:
            found = children[0]
        else:
            found = None
        degree[node] = found
    return degree[root]


def _coefficients(root, standing, steps):
    """`(c0, c1, c2)` of `root` along a piece of fraction `s`, every
    name at `standing[name] + steps[name] * s`. Called only on a level
    `_degree` classified as two or less, so a node it does not expand
    reads no moving name and is its one value."""
    values = {}
    root = as_node(root)
    for node in postorder([root]):
        if node.kind == 'num':
            found = (float(node.text), 0.0, 0.0)
        elif node.kind == 'name':
            found = (float(standing[node.text]),
                     float(steps.get(node.text, 0.0)), 0.0)
        else:
            parts = [values[child] for child in node.children]
            if node.kind == 'unary' and node.op == '-':
                a, = parts
                found = (-a[0], -a[1], -a[2])
            elif not (node.kind == 'binop'
                      and node.op in ('+', '-', '*', '/')):
                found = (float(GraphValue(node).evaluate(standing)), 0.0,
                         0.0)
            elif node.op == '+':
                a, b = parts
                found = (a[0] + b[0], a[1] + b[1], a[2] + b[2])
            elif node.op == '-':
                a, b = parts
                found = (a[0] - b[0], a[1] - b[1], a[2] - b[2])
            elif node.op == '*':
                a, b = parts
                found = (a[0] * b[0], a[0] * b[1] + a[1] * b[0],
                         a[0] * b[2] + a[1] * b[1] + a[2] * b[0])
            else:
                a, b = parts
                found = (a[0] / b[0], a[1] / b[0], a[2] / b[0])
        values[node] = found
    return values[root]


def _quadratic_root(c2, c1, c0, low, high):
    """The root of `c2 s^2 + c1 s + c0` in `[low, high]`, a stretch on
    which the polynomial is monotone: one square root, in the form of
    the two roots that cancels nothing. Where rounding puts it an ulp or
    two outside the stretch, the nearest candidate, clamped: the root
    only says where to start the far-side walk, which lands the event."""
    if _COUNTS is not None:
        _count('quadratic_solves')
    if c2 == 0.0:
        found = -c0 / c1
    else:
        disc = c1 * c1 - 4.0 * c2 * c0
        root = math.sqrt(disc) if disc > 0.0 else 0.0
        q = -0.5 * (c1 + math.copysign(root, c1))
        if q != 0.0:
            candidates = [q / c2, c0 / q]
        else:
            candidates = [-c1 / (2.0 * c2)]
        inside = [s for s in candidates if low <= s <= high]
        if inside:
            found = inside[0]
        else:
            found = min(candidates, key=lambda s: min(abs(s - low),
                                                      abs(s - high)))
    return min(max(found, low), high)


def _monotone(c2, c1, low, high):
    """`[low, high]` split at the parabola's vertex where it lies inside,
    so each stretch is monotone."""
    if c2 != 0.0:
        vertex = -c1 / (2.0 * c2)
        if low < vertex < high:
            return [low, vertex, high]
    return [low, high]


def _first_exceeding(c2, c1, c0, low, high):
    """The first fraction in `[low, high]` at which `c2 s^2 + c1 s + c0`
    is positive, or None: the first monotone stretch whose right end is
    positive holds it."""
    edges = _monotone(c2, c1, low, high)
    for a, b in zip(edges, edges[1:]):
        if c0 + b * (c1 + b * c2) > 0.0:
            if c0 + a * (c1 + a * c2) > 0.0:
                return a
            return _quadratic_root(c2, c1, c0, a, b)
    return None


def _quadratic_crossings(jump, standing, steps, described, coordinate,
                         first):
    """The first surfaces a level of degree two meets on the piece, at
    least `first` of them where there are, as `(fraction, level)` in
    path order, and whether every surface of the piece is among them:
    `JumpPlan._solved`'s contract with the left end exclusive and the
    right end inclusive, the piece split at the parabola's vertex so
    each stretch is monotone and holds each surface at most once."""
    from .solving import _first_surfaces

    c0, c1, c2 = _coefficients(jump.argument, standing, steps)
    edges = _monotone(c2, c1, 0.0, 1.0)
    found = []
    complete = True
    for low, high in zip(edges, edges[1:]):
        if _COUNTS is not None:
            _count('level_evaluations', 2)
        below = c0 + low * (c1 + low * c2)
        above = c0 + high * (c1 + high * c2)
        if above == below or not complete:
            continue
        levels, complete = _first_surfaces(jump, below, above, described,
                                           coordinate, True, first + 1)
        for level in levels:
            if level == below:
                continue
            found.append((_quadratic_root(c2, c1, c0 - level, low, high),
                          level))
    return sorted(found, key=lambda entry: entry[0]), complete


##############################################
# One compiled constraint

#: The free name a constraint level reads the bounded coordinate's OWN
#: value under: the value it held when the REQUEST STARTED, which is
#: ADR-109's committed-state rule with the request in the tick's place.
#: A `$`-prefixed name, so `_shape_of` reads it as the constant on the
#: path it is, and so it can never collide with a qualified bank id.
_OWN = '$own'

#: What a refusal from the shared bound compile calls itself here. A
#: simulation banks no joint coordinate, so a refusal raised on its
#: behalf must not say "the run".
_AUTHORITY = 'the simulation'

#: The name a law's source token is applied under while its graph is
#: being composed. Substituted away before anything reads the level, and
#: deliberately NOT `$`-prefixed, so a leak would be seen as a moving
#: name rather than silently read as a constant.
_TOKEN = '__source%d__'


def _text(graph):
    """One expression graph as the document's own text.

    Used where a LISTING is taken of a graph -- the identity's canonical
    lines -- and nowhere a document is written: a published slot holds
    the native graph, which the document's binding pass compiles.
    """
    return str(GraphValue(as_node(graph)))


def _floored_remainder(graph):
    """`graph` with every `%` node replaced by the FLOORED remainder the
    executor actually computes.

    The executor does not evaluate a commit law's graph at all: it calls
    the project's own Python callable with the bank's numbers, and
    Python's float `%` takes the sign of the DIVISOR. The document's `%`
    is the truncated remainder -- the sign of the DIVIDEND -- which both
    runtimes already evaluate identically (`GraphValue.evaluate` spells
    it `math.fmod`, and the viewer's is JavaScript's native `%`). So a
    law graph published as written would not mean what the executor
    computed, and the breach is INSIDE the framework rather than between
    the runtimes.

    CPython's `float_rem` is `mod = fmod(a, b); if (mod) { if ((b < 0)
    != (mod < 0)) mod += b; } else mod = copysign(0.0, b);` -- `fmod` is
    exact and the correction is a single IEEE addition -- so the
    document's own vocabulary reproduces it, with the same one rounding,
    as

        r + b * ((r != 0) * ((r < 0) != (b < 0)))

    The ONE divergence is the SIGN of a zero result under a negative
    divisor, which compares equal as a number in both runtimes and which
    nothing in the published vocabulary distinguishes.

    This applies to a LAW graph and to nothing else. An `at` cannot
    carry a `%` in any position -- `%` IS a jump and an event admits one
    jump node which must be a floor, ceil, sign or comparison -- and a
    CHAIN, a BOUND and a constraint LEVEL keep the document's `%`,
    because the framework EVALUATES those through the graph, so their
    published form already says exactly what the clip computed (design
    section 16).
    """
    root = as_node(graph)
    replaced = {}
    for node in postorder([root]):
        children = tuple(replaced.get(child, child) for child in node.children)
        if node.kind == 'binop' and node.op == '%':
            left, right = children
            remainder = _binop('%', left, right)
            correction = _binop(
                '*',
                _binop('!=', remainder, _num(0.0)),
                _binop('!=', _binop('<', remainder, _num(0.0)),
                       _binop('<', right, _num(0.0))))
            replaced[node] = _binop('+', remainder,
                                    _binop('*', right, correction))
        elif children != node.children:
            replaced[node] = ExpressionNode(node.kind, node.op, children,
                                            node.text)
    return replaced.get(root, root)


def _through_parts(graph, parts, placed):
    """A commit law read through where every part among its sources
    stands, as its event level is: no published expression names a part,
    which the bank does not hold."""
    if isinstance(graph, float) or not (parts or placed):
        return graph
    graph = _substituted(as_node(graph), {
        identifier: place for identifier, (place, _value) in placed.items()})
    return _substituted(graph, {
        identifier: motor.closed for identifier, motor in parts.items()})


def _published_law(graph):
    """One commit law expression, as the document carries it.

    A law returning a plain NUMBER publishes the number as a literal
    expression and never a null: a commit's law IS the value written,
    so a constant is an answer and not an absence -- the asymmetry with
    a running law edge, whose `null` means "contributes no increment".
    """
    if isinstance(graph, float):
        return GraphValue(_num(graph))
    return GraphValue(_floored_remainder(graph))


def _published_bound_value(bound, own):
    """One compiled bound, as the document carries it: a NUMBER where it
    is numeric, and otherwise the graph with `$own` replaced by the
    document's published own-name.

    `$own` cannot travel: the document's expression language admits
    exactly one `$`-name, `$t` (`core/expressions.py`), so a bound
    published with it would not even tokenize (design section 8).
    """
    node = as_node(bound)
    if node.kind == 'num':
        return float(node.text)
    return GraphValue(_substituted(node, {_OWN: _free(own)}))


def _renamed_plan(plan, own):
    """`plan` with `$own` replaced by the published own-name throughout
    its skeleton and every jump's level."""
    mapping = {_OWN: _free(own)}
    return JumpPlan(
        GraphValue(_substituted(as_node(plan.skeleton), mapping)),
        tuple(_Jump(jump.primitive, jump.placeholder,
                    GraphValue(_substituted(as_node(jump.argument), mapping)),
                    jump.shape)
              for jump in plan.jumps))


def _own_name(published):
    r"""The free name a published bound reads its own coordinate under.

    `_own`, lengthened by a leading underscore for as long as some
    published id EQUALS it -- `_placeholder_prefix`'s own rule with the
    digit-suffix match replaced by equality, there being one own-name
    and not a series (design section 8).
    """
    name = '_own'
    while name in published:
        name = '_' + name
    return name


def _num(value):
    return ExpressionNode('num', text=repr(float(value)))


def _free(text):
    return ExpressionNode('name', text=text)


def _binop(op, left, right):
    return ExpressionNode('binop', op, (left, right))


def _substituted(root, mapping):
    """`root` with every free name in `mapping` replaced by the SUBTREE
    it stands for.

    Composition is substitution and NEVER simplification: the graph goes
    on performing the arithmetic the enumeration performs, over the
    identical native values, which is what makes the simulation
    fit to judge its own constraints (design sections 2 and 10).
    """
    if not mapping:
        return root
    replaced = {}
    for node in postorder([root]):
        if node.kind == 'name' and node.text in mapping:
            replaced[node] = mapping[node.text]
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(
                    node.kind, node.op, children, node.text)
    return replaced.get(root, root)


def _slot_name(root, slot):
    from .solving import _named

    return _named(root, slot.node, slot.name)[0]


class _Chains:
    """Every bounded coordinate, and every coordinate a bound reads,
    composed into ONE expression graph over the bank.

    A relation's meaning at a pose is absolute -- the driven end IS the law
    applied to its sources -- so composing is SUBSTITUTION: the
    determining relation's law graph, with each source name replaced by
    that source's own graph, down to the bank's ids, which stay free
    names. A wiring contributes its scale, a derived coordinate its
    linear formula, a `law=` relation its inspected graph, and an
    INTERMEDIATE PORT is composed through and never stored -- which is
    exactly how the Curta's selectors are wired.

    What the bank cannot reach this way is refused BY NAME, naming the
    joint, the node, the side and where the chain broke: a stop that can
    never stop is a mistake in the model (design section 3).
    """

    def __init__(self, root, bank, coordinates, plays=(), judging=False,
                 motors=()):
        from machinome.motion.joints import declared_joints
        from machinome.motion.ports import get_coordinate

        from .solving import _units

        self.root = root
        self.bank = bank
        #: Whether a coordinate the model positions by its own code ends
        #: a chain as `_Unfollowed` -- a range on it is judged at a pose
        #: -- rather than as a refusal.
        self.judging = judging
        #: Every play of the tree by its record: a follower is composed
        #: through the play's formula over its source's chain and the
        #: memory the play keeps in the bank.
        self.plays = {id(play.record): play for play in plays}
        #: Every motor whose part ends a chain as a free NAME, by its
        #: record: an event reads such a part through where the motor
        #: carries it. A stop follows none, and gives none here.
        self.motors = {id(motor.record): motor for motor in motors}
        self.slots = {}
        self.joints = {}
        for identifier, (node, name) in coordinates.items():
            self.slots[identifier] = get_coordinate(node, name)
            for joint in declared_joints(type(node)).values():
                if name in joint.coordinates:
                    self.joints[identifier] = (node, joint)
                    break
        # What the REST RENDER solved, read off its own records: the one
        # authority on which relation, wiring or formula determines each
        # coordinate, and in which direction.
        self.determined = {}
        for assembly, _path, records, formulas, wirings in _units(root):
            for record in records:
                if record.direction == 'forward':
                    targets = record.driven_ends
                elif record.direction == 'backward':
                    targets = record.driver_ends
                else:
                    continue
                for index, end in enumerate(targets):
                    if end.slot is not None:
                        self.determined[id(end.slot)] = (
                            'law', assembly, record, index)
            for wiring in wirings:
                self.determined[id(wiring.target)] = (
                    'wiring', assembly, wiring, 0)
            for formula in formulas:
                slot = formula.slot_of(assembly)
                if slot.binder is formula:
                    self.determined[id(slot)] = (
                        'formula', assembly, formula, -1)
                    continue
                for index, (end, _factor) in enumerate(
                        formula.resolved_terms(assembly)):
                    if end.slot is not None and end.slot.binder is formula:
                        self.determined[id(end.slot)] = (
                            'formula', assembly, formula, index)
        self.cache = {}

    ##############################################
    # The chain

    def of(self, identifier, refuse, what):
        """`identifier`'s chain: a bank id is a free NAME, and a joint
        coordinate is the composition that determines it."""
        if identifier in self.bank:
            return _free(identifier)
        slot = self.slots.get(identifier)
        if slot is None:
            refuse(f'{what} is neither a declared input of this tree nor '
                   f'one of its joint coordinates, so the bank cannot '
                   f'reach it at all.')
        return self._of_slot(slot, refuse, what, ())

    def of_slot(self, slot, refuse, what):
        """`of` for one coordinate's own slot."""
        return self._of_slot(slot, refuse, what, ())

    def _of_end(self, end, refuse, what, seen):
        if end.slot is None:
            from .solving import _qualified

            identifier, qualified = _qualified(self.root, end)
            if not qualified or identifier not in self.bank:
                refuse(f"{what} is determined by '{identifier}', which is "
                       f'neither a declared driver nor a declared state of '
                       f'this tree, so the bank cannot reach it.')
            return _free(identifier)
        return self._of_slot(end.slot, refuse, what, seen)

    def _of_slot(self, slot, refuse, what, seen):
        key = id(slot)
        found = self.cache.get(key)
        if found is not None:
            return found
        if key in seen:
            refuse(f'{what} is determined by a CYCLE the rest render left '
                   f'standing: {_slot_name(self.root, slot)} is reached '
                   f'from itself. A pose retains nothing between '
                   f'requests, so there is no value to break the cycle '
                   f'with.')
        binder = getattr(slot, 'binder', None)
        entry = self.determined.get(key)
        # A play's follower is the play's, whatever bound it where the
        # machine was built: its rest value is the play's memory.
        held = (entry is not None and entry[0] == 'law'
                and id(entry[2]) in self.plays)
        if binder is None and not held:
            if getattr(slot, '_value', None) is None:
                # NOTHING determines it -- no relation, no wiring, no
                # derived formula and no author code -- so it is a
                # DECORATIVE range on a part that rests, and the chain is
                # the constant it stands at (design section 3).
                self.cache[key] = found = _num(0.0)
                return found
            # The assembly whose OWN simulate phase bound it, which the
            # rest render recorded -- not the node the slot belongs to,
            # which is typically the child being posed.
            author = getattr(slot, '_bound_by', None) or slot.node
            detail = (f'{what} is bound BY HAND, in '
                      f'{type(author).__name__}.simulate(): its value is '
                      f'whatever that code computes, from whatever it '
                      f'reads, so nothing can follow it along a request '
                      f'path. State the relation that moves '
                      f"'{_slot_name(self.root, slot)}', or drop the range.")
            if self.judging:
                raise _Unfollowed(detail)
            refuse(detail)
        if entry is None:
            refuse(f'{what} is bound by {binder!r}, for which the rest '
                   f'render recorded no chain, so the bank cannot reach '
                   f'it.')
        kind, assembly, obj, index = entry
        seen = seen + (key,)
        if kind == 'law':
            graph = self._law(assembly, obj, index, refuse, what, seen)
        elif kind == 'wiring':
            graph = self._of_slot(obj.slot, refuse, what, seen)
        else:
            graph = self._formula(assembly, obj, index, refuse, what, seen)
        if getattr(slot, 'scale', None) is not None:
            # The one conversion the binding path applies, applied here
            # as well: `ports.bind` multiplies by the sink's declared
            # scale, so a chain that skipped it would disagree with the
            # pose it has to agree with (design section 10).
            graph = _binop('*', graph, _num(slot.scale))
        self.cache[key] = graph
        return graph

    def _law(self, assembly, record, index, refuse, what, seen):
        described = (f'{record.described()}, stated by '
                     f'{type(assembly).__name__}')
        motor = self.motors.get(id(record))
        if motor is not None:
            return _free(motor.target)
        if record.relation.rate is not None:
            detail = (f'{what} is moved by {described}, a motor. A stop '
                      f'halts the signals its level reads and never the '
                      f'clock, and a motor\'s part goes on with the clock: '
                      f'there would be no signal for this stop to halt. '
                      f'A motor stands against a stop where its rate law '
                      f'states the stop, reading the part it moves.')
            if self.judging:
                # Judged at a pose, as a range the engine cannot follow
                # is: where a run ends and at each scheduled instant.
                raise _Unfollowed(detail)
            refuse(detail)
        play = self.plays.get(id(record))
        if play is not None:
            return _substituted(play.shape, {_SOURCE: self._of_end(
                record.driver_ends[0], refuse, what, seen)})
        if record.relation.self_read is not None:
            refuse(f'{what} is driven by {described}, whose law READS the '
                   f'coordinate it drives. A retained read is a HISTORY, '
                   f'and a pose retains nothing between requests: '
                   f'there is no value to read.')
        if record.direction == 'forward':
            sources, targets = record.driver_ends, record.driven_ends
        else:
            sources, targets = record.driven_ends, record.driver_ends
        tokens = [symbol(_TOKEN % position)
                  for position in range(len(sources))]
        try:
            if record.direction == 'backward':
                returned = record.law.inverse(tokens[0])
            else:
                returned = record.law.forward(*tokens)
        except Exception as failure:
            refuse(f'{what} is driven by {described}, whose law '
                   f'{record.law!r} cannot be applied to symbols '
                   f'({type(failure).__name__}: {failure}). A chain from '
                   f'the bank to a bounded coordinate is an expression '
                   f'over the bank: write the law with machinome.math, '
                   f'whose primitives are symbolic.')
        if len(targets) == 1:
            values = (returned,)
        else:
            try:
                length = len(returned)
            except TypeError:
                length = None
            if length != len(targets):
                refuse(f'{what} is driven by {described}, whose law '
                       f'returned {returned!r} for {len(targets)} driven '
                       f'ends, which is not a sequence of exactly '
                       f'{len(targets)} values.')
            values = returned
        graph = self._expression(values[index], refuse, what, described)
        names = free_names(graph)
        mapping = {}
        for position, end in enumerate(sources):
            token = _TOKEN % position
            if token in names:
                mapping[token] = self._of_end(end, refuse, what, seen)
        return _substituted(graph, mapping)

    def _formula(self, assembly, formula, index, refuse, what, seen):
        described = (f"the derived coordinate '{formula.described()}' "
                     f'({formula.written})')
        terms = formula.resolved_terms(assembly)
        constant = float(formula.resolved_constant(assembly))
        if index < 0:
            total = _num(constant)
            for end, factor in terms:
                total = _binop('+', total, _binop(
                    '*', self._of_end(end, refuse, what, seen),
                    _num(factor)))
            return total
        # Solved BACKWARD into one term, exactly as `Edge._linear` states
        # it: a derived coordinate is a coefficient map and a constant,
        # so the rearrangement is exact.
        own = float(terms[index][1])
        if own == 0.0:
            refuse(f'{what} is solved from {described}, in which its own '
                   f'coefficient is zero, so the formula does not '
                   f'determine it.')
        value = _binop('-', self._of_slot(
            formula.slot_of(assembly), refuse, what, seen), _num(constant))
        for position, (end, factor) in enumerate(terms):
            if position == index:
                continue
            value = _binop('-', value, _binop(
                '*', self._of_end(end, refuse, what, seen), _num(factor)))
        return _binop('/', value, _num(own))

    def _expression(self, value, refuse, what, described):
        """One law's return as the graph the chain composes, checked by
        the SAME walk a running law and a commit law are checked by."""
        if isinstance(value, bool):
            refuse(f'{what} is driven by {described}, whose law returned '
                   f'{value!r}, which is neither a number nor an '
                   f'expression.')
        if isinstance(value, (int, float)):
            return _num(value)
        if symbolic(value) is None:
            refuse(f'{what} is driven by {described}, whose law returned '
                   f'{value!r}, which is neither a number nor an '
                   f'expression over its sources.')

        def broke(detail):
            refuse(f'{what} is driven by {described}, and {detail}')

        root, _jumps = checked_expression(value, broke, 'a chain to a bound')
        return root


class Stop:
    """ONE bound met on a run's path: what stopped, which side of its
    range, what that bound evaluated to where it was met, what the
    coordinate is worth there, the instant it was met, and every input
    it halted with where it halted it, in native units as the bank holds
    them.

    ADR-108's vocabulary, and nothing is added to it. Several
    constraints met at ONE landing are several entries of one stop,
    exactly as several relations at one landing are one event.
    """

    __slots__ = ('coordinate', 'side', 'bound', 'value', 'time', 'signals')

    def __init__(self, coordinate, side, bound, value, time, signals):
        self.coordinate = coordinate
        self.side = side
        self.bound = bound
        self.value = value
        self.time = time
        self.signals = signals

    def __repr__(self):
        return (f'<stop {self.coordinate} {self.side} at {self.bound} '
                f'(value {self.value}, at {self.time} s, halting '
                f'{self.signals})>')

    def __eq__(self, other):
        return (isinstance(other, Stop)
                and (self.coordinate, self.side, self.bound, self.value,
                     self.time, self.signals)
                == (other.coordinate, other.side, other.bound, other.value,
                    other.time, other.signals))


class Bounded:
    """ONE compiled constraint: one side of one bounded coordinate's
    declared range, as a LEVEL over the bank and the one moving driver.

        high side:   g(t) = value(t) - bound(t)
        low  side:   g(t) = bound(t) - value(t)

    `value` is the chain `_Chains` composed; `bound` is the declared
    bound with its OWN coordinate taken at the value the request STARTED
    from (`_OWN`) and each read taken ALONG THE PATH through its own
    chain. A request admits the largest fraction at which `g` does not
    exceed `max(0, g(0))` (design sections 4 and 7).

    The classification is STRUCTURAL and decided ONCE, at construction,
    per DRIVER that can move the level -- exactly as cycle 1 classifies
    an `at`, through the same `_standing_except` substitution.
    """

    __slots__ = ('coordinate', 'side', 'node', 'joint', 'unit', 'chain',
                 'bound', 'level', 'names', 'chain_names', 'plan', 'plans',
                 'shapes', 'kinks', 'joints', 'described')

    def __init__(self, coordinate, side, node, joint, unit, chain, bound,
                 level):
        self.coordinate = coordinate
        self.side = side
        self.node = node
        self.joint = joint
        self.unit = unit
        self.chain = GraphValue(chain)
        self.bound = GraphValue(bound)
        self.level = GraphValue(level)
        self.names = tuple(sorted(free_names(level) - {_OWN}))
        self.chain_names = tuple(sorted(free_names(chain)))
        #: The level's own JUMP PLAN, before any input classifies it:
        #: the skeleton and the jump nodes in the graph's postorder, as
        #: `_plan_of` built them. `None` where the level carries no
        #: jump. This is what the document publishes; `plans` below is
        #: the same plan re-shaped per moving input, which is what a
        #: request solves over.
        self.plan = None
        self.plans = {}
        #: The level's SHAPE in each driver that moves it, decided once,
        #: structurally: `affine` is one division, `kinked` is cut at its
        #: own breakpoints, and a level that jumps is partitioned at its
        #: own surfaces and each piece solved by its skeleton.
        self.shapes = {}
        self.kinks = {}
        #: Per SET of drivers moving together on a piece, the plan the
        #: level is clipped on there, classified once (`together`).
        self.joints = {}
        self.described = f"the {side} bound of '{coordinate}'"

    def __repr__(self):
        return f'<constraint {self.described}>'

    ##############################################
    # The level, per request

    def moves_with(self, input_id):
        """Whether this constraint's level can move when `input_id`
        does. A level no driver moves is not examined for it, and costs
        nothing."""
        return input_id in self.plans

    def standing(self, bank):
        """The values this level reads, with the OWN coordinate taken at
        the value the request STARTS from."""
        values = {name: bank[name] for name in self.names}
        values[_OWN] = self.chain.evaluate(
            {name: bank[name] for name in self.chain_names})
        return values

    def threshold(self, values):
        """`h = max(0, g(0))`: the ordinary bound where the machine
        stands legally, and where it stands where it does not. A
        simulation standing outside a bound may move as long as it does
        not go FURTHER outside, and it may return -- nothing is ever
        clamped and nothing is silently repaired (design section 7)."""
        return max(0.0, self.level.evaluate(values))

    def at(self, values, input_id, value):
        held = dict(values)
        held[input_id] = value
        return self.level.evaluate(held)

    def together(self, names):
        """This constraint's plan along a piece on which every driver of
        `names` moves, two or more of them, as `(plan, kinks, shape)`:
        classified structurally once per set and kept.

        The skeleton may be straight in them together or of degree two
        (`quadratic`); every jump's argument must be straight in them
        together. Anything else is None, and the signal that would move
        them together is refused: a stop is solved and never searched.
        """
        key = frozenset(names)
        if key in self.joints:
            return self.joints[key]
        base = self.plans[next(iter(sorted(key)))]
        skeleton = as_node(base.skeleton)
        shape = _shape_of(_standing_except_all(skeleton, key))
        if shape is None and _degree(skeleton, key) == 2:
            shape = 'quadratic'
        entry = None
        if shape is not None:
            planned = []
            for jump in base.jumps:
                inner = _shape_of(_standing_except_all(
                    as_node(jump.argument), key))
                if inner is None:
                    break
                planned.append(_Jump(jump.primitive, jump.placeholder,
                                     jump.argument, inner))
            else:
                entry = (JumpPlan(base.skeleton, planned),
                         _KinkCuts(base.skeleton) if shape == 'kinked'
                         else None, shape)
        self.joints[key] = entry
        return entry

    def straight(self, names):
        """Whether this constraint's level is one straight line along any
        piece on which the drivers of `names` move: no jump, no kink and
        no product of two of them."""
        plan, _kinks, shape = self.together(names)
        return shape == 'affine' and not plan.jumps

    ##############################################
    # The clip

    def clip(self, values, input_id, start, delta, endpoint, threshold,
             timed=True):
        """The landing this constraint stops the path at, as
        `(fraction, landing)`, or `None` when it stops nothing.

        The path ends at `endpoint` itself, which `start + delta` may
        round away from. A landing short of it is a stop, however near:
        the two are compared as they are, since the landing's fraction
        of the travel may round to the whole of it.

        The path is partitioned at the level's OWN jump surfaces
        (`JumpPlan.cuts`); on each piece every jump node holds one
        branch, so the skeleton is affine or kinked there and its
        crossing of `threshold` is ONE DIVISION. The landing is then the
        nearest representable value of the input on the SATISFIED side,
        walked in float ordinal space with membership decided by
        EVALUATING the level and never by comparing a float to a bound
        (design section 6).

        The skeleton only says WHERE the level may be above its
        threshold (`_above`), and the walk looks for it there and no
        further. A cut is a solved fraction, so the end of a piece may
        lie a rounding on the other side of its jump, where the skeleton
        is not the level: a limit that comes to stand exactly where the
        part is reads past it there, and at no value the input takes.
        Such a stretch stops nothing, and the path goes on.
        """
        if _COUNTS is not None:
            _count('bound_clips')
        plan = self.plans.get(input_id)
        if plan is None or delta == 0.0:
            return None
        walk = {name: values[name] for name in self.names}
        walk[_OWN] = values[_OWN]
        walk[input_id] = start
        steps = {name: 0.0 for name in walk}
        steps[input_id] = delta
        steps = _RequestSteps(steps, input_id, endpoint)
        try:
            # Along a path time passes on, every surface is honest work;
            # one of no duration crossing more than the maximum is a
            # signal that wants a duration.
            cuts = plan.cuts(walk, steps, self.described, self.coordinate,
                             most=None if timed else _MAX_CROSSINGS)
        except TooManyEvents as failure:
            raise _too_many_stops(self, input_id, delta,
                                  getattr(failure, 'count', None)) from None
        direction = math.copysign(1.0, delta)

        def satisfied(value):
            if _COUNTS is not None:
                _count('bound_evaluations')
            return float(self.at(values, input_id, value) <= threshold)

        def value_at(fraction):
            return _along(walk, steps, fraction)[input_id]

        for left, right in zip(cuts, cuts[1:]):
            branches = plan._branches(
                walk, steps, (left + right) / 2.0, len(plan.jumps),
                self.described, self.coordinate)
            for where, until in self._above(plan, walk, steps, branches,
                                            left, right, threshold, input_id):
                if where == 0.0 and until is None:
                    # A level already AT its limit and pushed FURTHER
                    # admits ZERO travel: the request moves nothing,
                    # fires nothing and reports its stop (design section
                    # 9). Said here, off the crossing, rather than left
                    # to the walk: where the input stands at a value
                    # whose ulp is finer than the LEVEL's, the walk finds
                    # a landing half an ulp of the level beyond the start
                    # -- a travel the level cannot express -- and the low
                    # side of a bound would then admit what the high side
                    # of the same bound refuses, only because the
                    # coordinate happens to stand near zero (closure 1).
                    return 0.0, start
                landing = _last_inside(
                    satisfied, value_at(where),
                    value_at(right if until is None else until), direction,
                    lambda: _unstopped(self, input_id),
                    scale=max(abs(start), abs(endpoint)))
                if landing is None:
                    continue
                fraction = (landing - start) / delta
                if where == 0.0 or fraction <= 0.0:
                    # Stepped across where it starts, or already at its
                    # limit and pushed further: ZERO travel.
                    return 0.0, start
                return fraction, landing
        return None

    def _above(self, plan, walk, steps, branches, left, right, threshold,
               input_id):
        """Where the skeleton is above `threshold` on ONE piece of the
        partition, in path order, as fractions of the whole path: where
        that begins, and where it ends, `None` standing for the end of
        the piece.

        A piece whose LEFT end already exceeds it is one the level
        STEPPED across at the cut behind it: the stop is at the end of
        the last piece on which the level was satisfied, which is the
        landing rule with no special case. Where that stretch comes back
        inside, it is above only up to where it does, one division as
        its crossing is.

        A stretch between two kinks is straight, so one that rises
        exceeds `threshold` everywhere past its crossing. One still
        satisfied halfway from there to its end does not rise along it:
        it stands at its limit, and its end, a kink that was solved, is
        read a rounding beyond, where the bound has begun to rise. The
        stop is at that end, and the walk of `clip` lands it.
        """
        edges = (left, right)
        kinks = self.kinks.get(input_id)
        if kinks:
            def at(fraction):
                held = _along(walk, steps, fraction)
                held.update(branches)
                return held

            edges = (left,) + kinks.between(at, left, right) + (right,)
        for low, high in zip(edges, edges[1:]):
            if _COUNTS is not None:
                _count('bound_evaluations', 2)
            below = plan._substituted(walk, steps, low, branches)
            above = plan._substituted(walk, steps, high, branches)
            if below > threshold:
                yield low, _back_inside(low, high, below, above, threshold)
                continue
            if above <= threshold:
                continue
            where = low + (high - low) * (threshold - below) / (above - below)
            if kinks:
                if _COUNTS is not None:
                    _count('bound_evaluations')
                halfway = plan._substituted(walk, steps, (where + high) / 2.0,
                                            branches)
                if halfway <= threshold:
                    where = high
            yield where, None

    def clip_joint(self, values, first, end, names, threshold):
        """`clip` along a straight piece from `first` to `end` on which
        every driver of `names` moves with the clock, landed in the
        CLOCK: as `(fraction, instant)`, the last representable instant
        at which the level is satisfied, or None when the piece is
        clear. Every name is read at the fraction of the piece the
        instant is. An instant short of the piece's end is a stop,
        however near: the two are compared as they are, since the
        instant's fraction of the piece may round to the whole of it."""
        if _COUNTS is not None:
            _count('bound_clips')
        plan, kinks, shape = self.together(names)
        walk = {name: values[name] for name in self.names}
        walk[_OWN] = values[_OWN]
        steps = {name: 0.0 for name in walk}
        final = {}
        for name in names:
            walk[name] = first[name]
            steps[name] = end[name] - first[name]
            final[name] = end[name]
        steps = _JointSteps(steps, final)
        # The clock moves along a joint piece, so time passes on it.
        cuts = plan.cuts(walk, steps, self.described, self.coordinate,
                         most=None)
        start, stop = first[CLOCK_NAME], end[CLOCK_NAME]

        def satisfied(instant):
            if _COUNTS is not None:
                _count('bound_evaluations')
            held = dict(walk)
            at = _at_instant(first, end, instant)
            for name in names:
                held[name] = at[name]
            return float(self.level.evaluate(held) <= threshold)

        def instant_at(fraction):
            return (stop if fraction == 1.0
                    else start + (stop - start) * fraction)

        for left, right in zip(cuts, cuts[1:]):
            branches = plan._branches(
                walk, steps, (left + right) / 2.0, len(plan.jumps),
                self.described, self.coordinate)
            for where, until in self._above_joint(
                    plan, kinks, shape, walk, steps, branches, left, right,
                    threshold):
                if where == 0.0 and until is None:
                    return 0.0, start
                landing = _last_inside(
                    satisfied, instant_at(where),
                    instant_at(right if until is None else until), 1.0,
                    lambda: _unstopped(self, ', '.join(sorted(names))),
                    scale=max(abs(start), abs(stop)))
                if landing is None:
                    continue
                fraction = (landing - start) / (stop - start)
                if where == 0.0 or fraction <= 0.0:
                    return 0.0, start
                return fraction, landing
        return None

    def _above_joint(self, plan, kinks, shape, walk, steps, branches,
                     left, right, threshold):
        """`_above` on one piece of the partition of a joint path: one
        division where the skeleton is straight, one square root per
        monotone stretch where it is of degree two.

        A straight stretch still satisfied halfway from its crossing to
        its end stands at its limit, and the stop is at that end, as in
        `_above`. A level of degree two holds no kink, so one flat
        along a stretch rises only at a cut."""
        edges = (left, right)
        if kinks:
            def at(fraction):
                held = _along(walk, steps, fraction)
                held.update(branches)
                return held

            edges = (left,) + kinks.between(at, left, right) + (right,)
        for low, high in zip(edges, edges[1:]):
            if _COUNTS is not None:
                _count('bound_evaluations', 2)
            below = plan._substituted(walk, steps, low, branches)
            above = plan._substituted(walk, steps, high, branches)
            if shape == 'quadratic':
                held = dict(walk)
                held.update(branches)
                c0, c1, c2 = _coefficients(plan.skeleton, held, steps)
                c0 -= threshold
                if below > threshold:
                    back = _first_exceeding(-c2, -c1, -c0, low, high)
                    if back is None and above <= threshold:
                        back = high
                    yield low, back
                    if back is None:
                        continue
                    low = back
                where = _first_exceeding(c2, c1, c0, low, high)
                if where is not None:
                    yield where, None
                continue
            if below > threshold:
                yield low, _back_inside(low, high, below, above, threshold)
                continue
            if above <= threshold:
                continue
            where = low + (high - low) * (threshold - below) / (above - below)
            if kinks:
                if _COUNTS is not None:
                    _count('bound_evaluations')
                halfway = plan._substituted(walk, steps, (where + high) / 2.0,
                                            branches)
                if halfway <= threshold:
                    where = high
            yield where, None


class _Level:
    """One compiled constraint as ONE request reads it: the values its
    level stands at when the request begins, and the threshold those
    values give it. Both are read ONCE, at the request's start (design
    section 8)."""

    __slots__ = ('bounded', 'values', 'threshold')

    def __init__(self, bounded, bank):
        self.bounded = bounded
        self.values = bounded.standing(bank)
        self.threshold = bounded.threshold(self.values)

    def after(self, bank):
        """This constraint as the rest of the run meets it, once an event
        has left `bank` with another value for a state it reads: every
        name read from there, its OWN coordinate still at the value the
        run started from. The threshold is the run's own; where the event
        itself left the coordinate beyond it, the level it left, so the
        coordinate may come back and may not go further."""
        again = _Level.__new__(_Level)
        again.bounded = self.bounded
        again.values = {name: bank[name] for name in self.bounded.names}
        again.values[_OWN] = self.values[_OWN]
        again.threshold = max(self.threshold,
                              self.bounded.level.evaluate(again.values))
        return again


##############################################
# Compiling the bounds of a tree

def compile_bounds(root, drivers, states, plays=(), judged=None):
    """Every declared bound of `root`'s tree, compiled into a constraint
    level over the bank -- and the coordinates the simulation
    therefore judges itself.

    `plays` are the tree's compiled plays: a coordinate a play chain
    reaches is composed through each play's formula, over the memory it
    keeps in the bank.

    A range the engine cannot follow along a path -- on a coordinate the
    model positions by its own code, one a law curved in an input
    positions, or a part a motor moves, directly or through the relations
    after it; itself or through a coordinate its bound reads -- is not
    compiled: it is judged at the pose, and `judged`, where given, is
    appended `(coordinate, why)` for each.

    Returns `(constraints, marks)`, `marks` being the `(id(node), joint
    name)` identities design section 10 holds for the duration of one
    request's pose.
    """
    from .solving import _compiled_spans, qualified_coordinates

    inputs = dict(drivers)
    inputs.update(states)
    coordinates = qualified_coordinates(root)
    spans, reads = _compiled_spans(root, inputs, coordinates,
                                   authority=_AUTHORITY)
    if not spans:
        # A tree with no ranged joint compiles nothing and pays
        # nothing: the request is cycle 1's request, field for field.
        return (), frozenset()
    chains = _Chains(root, set(inputs) | {play.held_id for play in plays},
                     coordinates, plays, judging=True)
    found = []
    marks = set()
    for identifier, low, high, unit in spans:
        node, joint = chains.joints[identifier]
        try:
            sides = [_constrained(
                chains, drivers, identifier, node, joint, unit, side, bound,
                reads.get((identifier, side), ()))
                for side, bound in (('low', low), ('high', high))
                if bound is not None]
        except _Unfollowed as unfollowed:
            # A range the engine cannot follow along a path is no stop:
            # its joint is left unmarked, so the pose a run makes where
            # it ends, and at each instant scheduled inside it, judges
            # it, and a position beyond it refuses the run.
            if judged is not None:
                judged.append((identifier, unfollowed.detail))
            continue
        marks.add((id(node), joint.name))
        found.extend(sides)
    return tuple(found), frozenset(marks)


def _constrained(chains, drivers, identifier, node, joint, unit, side, bound,
                 read_ids):
    """One side of one declared range, as the level a request is clipped
    against, with every refusal design section 3 and section 5 state."""
    from machinome.motion.joints import _binding_site, _where

    def refuse(detail):
        site, named = _binding_site(node, joint)
        raise MachineError(
            f"{_where(site)}: {named} -- the coordinate "
            f"'{identifier}' -- declares a {side} bound, and {detail}")

    chain = chains.of(identifier, refuse, f"the coordinate '{identifier}'")
    positions = [(f"the coordinate '{identifier}'", chain)]
    if isinstance(bound, float):
        compiled = _num(bound)
    else:
        mapping = {identifier: _free(_OWN)}
        for read_id in read_ids:
            mapping[read_id] = chains.of(
                read_id, refuse, f"its read '{read_id}'")
            positions.append((f"its read '{read_id}'", mapping[read_id]))
        compiled = _substituted(as_node(bound), mapping)
    for what, graph in positions:
        # A position a law curved in an input gives is not followed
        # along a path: the range is judged at the pose instead. A
        # bound whose own expression curves is refused below.
        curved = _curved_in(graph, drivers, refuse)
        if curved is not None:
            raise _Unfollowed(
                f'{what} is positioned through a law that CURVES as '
                f"'{curved[0]}' moves: {_curving(curved[1], curved[0])}.")
    if side == 'high':
        level = _binop('-', chain, compiled)
    else:
        level = _binop('-', compiled, chain)
    root, jumps = checked_expression(level, refuse, 'a bound')
    _over_the_bank(chains, root, refuse)

    def unsupported(detail):
        # The running engine's refusal of the same graph, stated as this
        # bound's other refusals are.
        site, named = _binding_site(node, joint)
        raise MachineError(
            f"{_where(site)}: {named} -- the coordinate "
            f"'{identifier}' -- declares a {side} bound, and {detail}")

    _refuse_a_jump_in_a_side(root, jumps, unsupported)
    plan = _plan_of(root, jumps)
    skeleton = as_node(plan.skeleton)
    entry = Bounded(identifier, side, node, joint, unit, chain, compiled,
                    root)
    entry.plan = plan if plan.jumps else None
    moving = free_names(root)
    for input_id in sorted(drivers):
        if input_id not in moving:
            # This driver cannot move this level at all: the constraint
            # is not examined for it, and costs nothing.
            continue
        shape = _shape_of(_standing_except(skeleton, input_id))
        if shape is None:
            refuse(_curves(level, input_id))
        planned = []
        for jump in plan.jumps:
            argument = as_node(jump.argument)
            inner = _shape_of(_standing_except(argument, input_id))
            if inner is None:
                refuse(_curves(argument, input_id))
            planned.append(_Jump(jump.primitive, jump.placeholder,
                                 jump.argument, inner))
        entry.plans[input_id] = JumpPlan(plan.skeleton, planned)
        entry.shapes[input_id] = shape
        if shape == 'kinked':
            entry.kinks[input_id] = _KinkCuts(plan.skeleton)
    return entry


def _over_the_bank(chains, level, refuse):
    """Every free name of a compiled constraint is a BANK ID, `$own`
    aside -- or the bound is refused by name (OpenSpec change
    ``time-without-running``, design section 7).

    ADR-126 promised that what the bank cannot reach through a chain is
    refused by name, and its implementation left one hole: a relation
    whose law FACTORY captured the clock at realization composes the
    ANIMATION SYMBOL into the chain, which reaches `Bounded.standing`
    and dies there with a bare `KeyError`. The rule is stated GENERALLY,
    over any name that survives, so it covers the clock and whatever
    else ever leaks.

    A clock-driven coordinate is the case that found it, and it is
    named: a stop is compiled over the bank, and nothing about
    a clock is banked for a request to stop against.
    """
    unknown = sorted(name for name in free_names(level)
                     if name != _OWN and name not in chains.bank)
    if not unknown:
        return
    named = ', '.join(f"'{name}'" for name in unknown)
    clock = ''
    animation = [name for name in unknown if name.startswith('$')]
    if animation:
        clock = (f" The name '{animation[0]}' is the ANIMATION "
                 f"SYMBOL an unbound read of `time` gives, so a law= "
                 f"factory that "
                 f"read the owner's time at realization and closed over "
                 f"it composed a clock into this chain: a stop "
                 f"is compiled over the bank -- the drivers and the "
                 f"states -- and a clock-driven coordinate is not "
                 f"something a stop can hold. Drop the range from this "
                 f"joint, or state the relation from a declared driver "
                 f"and name '{CLOCK_NAME}' among a committing "
                 f"relation's sources instead.")
    refuse(f'the chain that reaches it carries {named}, which the bank '
           f'has not got: the bank is every declared driver and every '
           f'declared state of this tree, and a stop is judged over '
           f'it.{clock}')


def _curves(level, input_id):
    return (f"its constraint level CURVES as '{input_id}' moves: "
            f'{_curving(level, input_id)}. A stop is SOLVED and '
            f'never searched, so the level a bound states -- the bounded '
            f"coordinate's chain against the bound itself -- must be "
            f'affine in the moving driver, or kinked by abs, min or max '
            f'over quantities that are. Restate the bound, or the '
            f'relations that reach it, on a level the driver enters '
            f'linearly.')


class _Unfollowed(Exception):
    """A range the engine cannot follow along a path, raised where its
    chain or its position says so and caught where the bounds are
    compiled, which leaves the range to be judged at a pose."""

    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


def _curved_in(graph, drivers, refuse):
    """`(input, graph)` for the first declared input `graph` curves in,
    and the part of it that curves, or `None` where it is straight or
    kinked in every input: the classification a bound's level is given,
    made of one position."""
    root, jumps = checked_expression(graph, refuse, 'a bound')
    moving = free_names(root)
    plan = _plan_of(root, jumps)
    skeleton = as_node(plan.skeleton)
    for input_id in sorted(drivers):
        if input_id not in moving:
            continue
        if _shape_of(_standing_except(skeleton, input_id)) is None:
            return input_id, root
        for jump in plan.jumps:
            argument = as_node(jump.argument)
            if _shape_of(_standing_except(argument, input_id)) is None:
                return input_id, argument
    return None


def _settling(fired, relation, instant, name, landing, asked, timeless):
    """Count one event of `relation`, at `instant`, landed in `name` at
    `landing`, and refuse the run where the relation has fired more than
    `_MAX_CROSSINGS` times in a row with no time passing between.

    No time passes between two events of one relation where the second
    is at the instant of the first, or landed in the same name at the
    same value or at the next representable one beyond it: the relation
    fired again as soon as it could. Any other event of it starts the
    count again, so however many events the time a run covers holds,
    none is counted against it. What is kept is one entry per relation.
    """
    last = fired.get(id(relation))
    if last is not None and _no_time_between(last, instant, name, landing):
        row = last[3] + 1
    else:
        row = 1
    fired[id(relation)] = (instant, name, landing, row)
    if row > _MAX_CROSSINGS:
        if relation.motor is not None:
            raise _chattering(relation, asked)
        raise _never_settles(relation, asked, name, timeless)


def _no_time_between(last, instant, name, landing):
    then, landed_in, there, _row = last
    if instant == then:
        return True
    if landed_in != name:
        return False
    beyond = math.nextafter(there, math.copysign(math.inf, landing - there))
    return landing == there or landing == beyond


def _never_settles(relation, asked, name, timeless):
    if timeless:
        return TooManyEvents(
            f"{asked}: a signal of zero duration carries '{name}' across "
            f'more than {_MAX_CROSSINGS} surfaces of the committing '
            f'relation {relation.described} at one instant, and an event '
            f'at each would be more than {_MAX_CROSSINGS} events of one '
            f'relation in a row with nothing between them. Give the signal '
            f"a duration (sim.signal('{name}', ..., duration=...)), and its "
            f'events are spread over it. The run committed nothing: the '
            f'bank and the tree stand as they were.')
    return TooManyEvents(
        f'{asked}: the committing relation {relation.described} fires '
        f'again as soon as it has fired, more than {_MAX_CROSSINGS} times '
        f'in a row with no time passing between them -- each event leaves '
        f'its level on the near side of a surface the next representable '
        f"value of '{name}' crosses -- so the machine never settles. A "
        f'relation fires where its level crosses a surface, and its law '
        f'must not set that surface where it fired. The run committed '
        f'nothing: the bank and the tree stand as they were.')


def _too_many_stops(bounded, input_id, delta, count):
    reached = 'more than' if count is None else count
    return TooManyEvents(
        f"a signal of zero duration moving '{input_id}' by {delta!r} "
        f'would cross {reached} surfaces of {bounded.described} at one '
        f'instant, and {_MAX_CROSSINGS} is the most one level is admitted '
        f'to cross at one instant. Give the signal a duration. The run '
        f'committed nothing: the bank and the tree stand as they were.')


def _commit_out_of_range(level, held, asked):
    """A COMMIT inside a run left a compiled coordinate outside its
    bound, judged by the simulation itself, over the final bank, through
    the same chain the clip used.

    What a signal carries to a bound, wherever an event has put it, is
    halted there (`Machine._cut_short`), so only what an event itself
    wrote is judged here, and the run is refused however short it is.
    Raised as `JointRangeError` -- the kind the joints capability
    already exports for exactly this: the run commits NOTHING and never
    poses.
    """
    from machinome.motion.joints import (JointRangeError, _binding_site,
                                         _where)

    bounded = level.bounded
    site, named = _binding_site(bounded.node, bounded.joint)
    return JointRangeError(
        f"{_where(site)}: {named} -- the "
        f"coordinate '{bounded.coordinate}' -- declares a {bounded.side} "
        f'bound of {bounded.bound.evaluate(held)} '
        f"{bounded.unit or 'units'}, and {asked} ends with it at "
        f'{bounded.chain.evaluate(held)}, which is outside it. An event '
        f'inside the run wrote a state that left it there: a stop halts a '
        f'signal, and nothing halts what an event writes. The run '
        f'committed nothing: the bank, the tree and the record stand as '
        f'they were. Write a value that leaves the part inside its range, '
        f'or give the range room for it.')


def _back_inside(low, high, below, above, threshold):
    """Where a straight stretch that begins above `threshold` comes back
    to it, as a fraction of the path: one division. None where it does
    not before its end."""
    if above > threshold:
        return None
    return low + (high - low) * (below - threshold) / (below - above)


def _last_inside(satisfied, star, last, direction, unlanded, scale):
    """The last value a path takes with a level inside its limit, going
    `direction`, where the level was solved to be above it from `star` to
    `last`: landed by the walk every landing uses. None where the level
    is above its limit at no value the walk reads up to `last`, so that
    there is nothing to stop at: what the solution says is above is then
    the rounding of a cut."""
    def inside(value):
        return (0.0 if direction * (value - last) > 0.0
                else satisfied(value))

    landing = far_side_of(inside, 0.0, star, -direction, unlanded,
                          scale=scale)
    beyond = math.nextafter(landing, math.copysign(math.inf, direction))
    return None if direction * (beyond - last) > 0.0 else landing


def _unstopped(bounded, input_id):
    from .solving import LandingInvariantError

    return LandingInvariantError(
        f'{bounded.described}: the level was crossed on this request and '
        f"no value of '{input_id}' within reach of the crossing's own "
        f'arithmetic reads the satisfied side, so the stop placed the '
        f'input nowhere. That is a broken invariant of the event '
        f'solver. The request committed nothing.')


##############################################
# The value objects a request reports

class Commit:
    """ONE EVENT: the instant it happened, where every input with a
    signal on its way stood at it, which committing relation (or
    relations) fired there, and what they wrote.

    One entry per EVENT rather than per relation, because relations that
    land on one float ARE one event -- they read the same pre-event bank
    and their targets take their results together, and declaration order
    is not observable between them. `relation` is the relation as
    written where one fired, and the relations joined where several did.
    `signals` holds every input with a signal on its way in native units,
    as the bank holds them.
    """

    __slots__ = ('relations', 'targets', 'time', 'signals')

    def __init__(self, relations, targets, time, signals):
        self.relations = tuple(relations)
        self.targets = targets
        self.time = time
        self.signals = signals

    @property
    def relation(self):
        if len(self.relations) == 1:
            return self.relations[0]
        return ' & '.join(self.relations)

    def __repr__(self):
        return (f'<commit {self.relation} at {self.time} s '
                f'{self.signals} -> {self.targets}>')

    def __eq__(self, other):
        return (isinstance(other, Commit)
                and (self.relations, self.targets, self.time, self.signals)
                == (other.relations, other.targets, other.time,
                    other.signals))


class _Signal:
    """One signal: an input carried straight from where it stood when
    the signal was sent to its target, over a duration of machine time.

    Its position at an instant is read from the line it was given and
    never from the bank, so a signal spanning many runs does not drift
    by the rounding of each run's ends; from its end instant on it stands
    exactly at its target. Both instants and both values are the bank's,
    in seconds and in the input's native units.
    """

    __slots__ = ('input', 'origin', 'began', 'target', 'ends', 'scale',
                 'status', 'reached', 'listed')

    def __init__(self, input_id, origin, began, target, ends, scale):
        self.input = input_id
        self.origin = origin
        self.began = began
        self.target = target
        self.ends = ends
        self.scale = scale
        self.status = 'active'
        #: Where the input stood when the signal stopped being on its
        #: way, and `None` while it is.
        self.reached = None
        #: Whether a run has listed it on its way: only such a signal,
        #: replaced, is listed `cancelled` by the next run.
        self.listed = False

    def at(self, instant):
        if instant >= self.ends:
            return self.target
        if instant <= self.began:
            return self.origin
        return self.origin + (self.target - self.origin) * (
            (instant - self.began) / (self.ends - self.began))

    def ended(self, status, reached):
        self.status = status
        self.reached = reached

    def admitted(self, bank):
        """The travel since the signal was sent, in DESIGN units."""
        stood = self.reached if self.reached is not None else bank[self.input]
        travel = stood - self.origin
        return travel if self.scale is None else travel * self.scale

    def __repr__(self):
        return (f'<signal {self.input} {self.origin} -> {self.target}, '
                f'{self.began} to {self.ends} s, {self.status}>')


class _Outcome:
    """Where one signal got to by the end of a run: its input, its travel
    since it was sent in design units, and one of `active`, `completed`,
    `blocked` and `cancelled`."""

    __slots__ = ('input', 'admitted', 'status', '_signal')

    def __init__(self, input_id, admitted, status, signal=None):
        self.input = input_id
        self.admitted = admitted
        self.status = status
        #: The signal this outcome is of, by identity: what merges the
        #: outcomes of a run split at scheduled instants.
        self._signal = signal

    def __repr__(self):
        return (f'<signal {self.input} {self.status}, admitted '
                f'{self.admitted}>')

    def __eq__(self, other):
        return (isinstance(other, _Outcome)
                and (self.input, self.admitted, self.status)
                == (other.input, other.admitted, other.status))


class Run:
    """What one `run` did: the instant it started at and the one it
    ended at, the events it found in the order they happened, the stops
    it met, and where every signal on its way got to."""

    __slots__ = ('origin', 'end', 'commits', 'stops', 'signals')

    def __init__(self, origin, end, commits, stops, signals):
        self.origin = origin
        self.end = end
        self.commits = tuple(commits)
        self.stops = tuple(stops)
        self.signals = tuple(signals)

    def __repr__(self):
        stopped = '' if not self.stops else f', {len(self.stops)} stops'
        return (f'<run {self.origin} -> {self.end} s: '
                f'{len(self.commits)} commits{stopped}, '
                f'{len(self.signals)} signals>')


def _merged(runs):
    """One `Run` of consecutive runs: the first's origin and the last's
    end, every commit and stop in order, and one entry per signal, the
    last any of them reported, in the order each was first reported."""
    outcomes = {}
    for ran in runs:
        for outcome in ran.signals:
            outcomes.pop(id(outcome._signal), None)
            outcomes[id(outcome._signal)] = outcome
    first = {}
    for ran in runs:
        for outcome in ran.signals:
            first.setdefault(id(outcome._signal), len(first))
    ordered = sorted(outcomes.items(), key=lambda item: first[item[0]])
    return Run(runs[0].origin, runs[-1].end,
               [commit for ran in runs for commit in ran.commits],
               [stop for ran in runs for stop in ran.stops],
               [outcome for _key, outcome in ordered])


class MachineSnapshot:
    """A simulation's whole state as a value object: the model it
    was taken over, the bank, and the identity of the machine, which
    `restore` compares.

    `identity` is that string, or the machine a snapshot was just taken
    over, which is asked for it when somebody reads it."""

    __slots__ = ('model', 'values', '_over')

    def __init__(self, model, values, identity):
        self.model = model
        self.values = dict(values)
        self._over = identity

    @property
    def identity(self):
        if isinstance(self._over, Machine):
            self._over = self._over.identity
        return self._over

    def __reduce__(self):
        return MachineSnapshot, (self.model, self.values, self.identity)

    def __repr__(self):
        return f'<snapshot of {self.model}: {self.values}>'

    def __eq__(self, other):
        return (isinstance(other, MachineSnapshot)
                and (self.model, self.values) == (other.model, other.values)
                and (self._over is other._over
                     or self.identity == other.identity))

    __hash__ = None


##############################################
# The executor

class Machine:
    """One simulation: the bank, the compiled relations, the signals on
    their way and the runs that let time pass."""

    def __init__(self, sim, node, drivers, states, instructions,
                 state=None, record=None, controls=None):
        _enter()
        self.sim = sim
        self.node = node
        self.drivers = drivers
        self.states = states
        declared = set(drivers) | set(states) | {CLOCK_NAME}
        #: Every motor of the tree: a part a `rate=` relation moves, and
        #: the memory this simulation keeps for it in the bank under ids
        #: it minted, which no declared id can be.
        taken = declared | {_own_name(declared)}
        self._motors = _compiled_motors(node, drivers, states, taken)
        #: Every play of the tree, in the order of its chain: a follower
        #: held where its source last changed course, which this
        #: simulation poses itself from the source and the memory.
        self._plays = _compiled_plays(node, drivers, taken | {
            name for motor in self._motors for name in motor.memory})
        self.relations = compile_machine(node, drivers, states, instructions,
                                         motors=self._motors,
                                         plays=self._plays)
        # Every declared bound of the tree, compiled ONCE into a
        # constraint level over the bank, and the coordinates this
        # simulation therefore judges itself during a request (OpenSpec
        # change ``a-bound-stops-the-request``, design sections 2 and 10).
        #: Every range the engine cannot follow along a path, by
        #: coordinate, with why: judged at the pose a run makes where it
        #: ends and at each instant scheduled inside it.
        judged = []
        self.bounds, self.marks = compile_bounds(node, drivers, states,
                                                 self._plays, judged)
        self.judged = tuple(judged)
        self.bank = {identifier: declaration.default
                     for identifier, declaration in drivers.items()}
        self.bank.update({identifier: declaration.default
                          for identifier, declaration in states.items()})
        # Every machine's clock: in SECONDS, initial zero, under the bare
        # qualified id `time` -- the one global snapshot entry the state
        # delivery already reserves, so no collision with a driver or a
        # state is possible: a root-declared one of that name is already
        # refused at class definition for shadowing the assembly member.
        # Only a run moves it, and no model reads it: a motor's part is
        # where the clock enters what the tree stands at.
        self.bank[CLOCK_NAME] = 0.0
        #: The ids of the memory the motors keep: in the bank, so a
        #: snapshot carries them, and never in `state`, which is what
        #: the model declares and the clock.
        self._memory = frozenset(name for motor in self._motors
                                 for name in motor.memory) | frozenset(
            play.held_id for play in self._plays)
        #: Whether anything keeps memory a run captures.
        self._memorised = bool(self._motors or self._plays)
        #: The free name every published bound reads its own
        #: coordinate's start-of-request value under. `$own` cannot
        #: travel -- the document's expression language admits exactly
        #: one `$`-name, `$t` -- so the name is MINTED here and
        #: DECLARED as the block's `own`, which is `program.clock`'s pattern
        #: (design section 8).
        self.own = _own_name(set(self.bank))
        for name in sorted(self._memory):
            self.bank[name] = 0.0
        #: Where each play holds its follower where the machine is
        #: built: where the rest render left it.
        self._rest = _rest_held(self._plays)
        self.bank.update(self._rest)
        # The ids the MODEL declares: what a refused snapshot's message
        # names the model by.
        declared = set(drivers) | set(states)
        self.model = f'{type(node).__name__}({",".join(sorted(declared))})'
        for identifier, value in (state or {}).items():
            if identifier not in self.bank or identifier in self._memory:
                known = ', '.join(sorted(set(self.bank) - self._memory)) \
                    or 'none'
                raise ValueError(
                    f"state={{'{identifier}': ...}} names no declared "
                    f'driver or state of {type(node).__name__}. A '
                    f'session is opened over the bank, by qualified id; '
                    f'declared: {known}.')
            self.bank[identifier] = value
        # A follower outside what its source admits where the machine
        # starts is refused, never carried into the interval.
        _admitted(self._plays, self.bank)
        if self._plays:
            # The followers are this simulation's to pose from now on;
            # the next simulation over this tree releases them first.
            node.__dict__['_held_slots'] = [
                play.record.driven_ends[0].slot for play in self._plays]
        if self._motors:
            # Every motor captured where the machine starts: nothing
            # carried yet, the rate its inputs give it there.
            self.bank.update(_captured(self._motors, self.bank, self.bank,
                                       self.bank[CLOCK_NAME]))
        #: The simulation's own relations, one per switch of a motor's
        #: rate law, located beside the model's committing relations;
        #: and every relation a run locates, in that order.
        self._captures = _captures_of(self._motors, drivers)
        self._located = self.relations + self._captures
        self._ring = deque(maxlen=record) if record else None
        # A stop is a BOUND OF A COORDINATE, which stops motion, and a
        # commit is a VALUE THE MACHINE WROTE: a reader counting strokes
        # must not have to filter out interlocks, so the two rings are
        # two (ADR-108's own reason, taken for the request).
        self._stops = deque(maxlen=record) if record else None
        #: The instructions by qualified name, each `(node, path,
        #: instruction)`: a signal naming one sends the signals it
        #: states, and a signal's refusal of a name nothing declares
        #: lists them beside the inputs.
        self.instructions = instructions
        self.instruction_names = tuple(sorted(instructions))
        #: Every signal on its way, by input, in the order sent; and, by
        #: input, the one a run listed on its way and that was replaced,
        #: or ended by a restore, since: the next run lists it
        #: `cancelled`. A signal sent and replaced with no run between is
        #: listed by no run and not kept, so however many signals a
        #: stopped machine is sent, it keeps no more than two per input.
        self._signals = {}
        self._replaced = {}
        #: Every input a part's position reads, derived the first time a
        #: signal of zero duration asks (`_placed`).
        self._positions = None
        #: Every state some constraint reads: an event that changes none
        #: of them leaves every stop of its run where it was located.
        self._bound_states = frozenset(states) & frozenset().union(*(
            bounded.names for bounded in self.bounds))
        #: Per relation and per constraint, the inputs whose motion can
        #: move its level, the clock included where the relations read
        #: it: what decides, piece by piece, what is examined at all.
        self._reads = [frozenset(name for name, jump in relation.jumps.items()
                                 if jump.shape != 'constant')
                       for relation in self._located]
        self._read = frozenset().union(*(
            relation.jumps for relation in self._located))
        #: Every motor whose part some relation reads, a switch of its own
        #: rate included: through it the clock moves that relation's level.
        self._read_motors = tuple(
            motor for motor in self._motors
            if any(motor.since_id in relation.read_ids
                   for relation in self._located))
        self.initial = MachineSnapshot(self.model, self.bank, self)
        self.pose()
        #: Every declared control, compiled off the posed tree: the part
        #: a hand takes hold of, the joint and coordinate its gesture is,
        #: and the instruction or the input it sends.
        self.controls, self._reached = (
            _compiled_machine_controls(node, drivers, states, self._plays,
                                       controls, instructions)
            if controls else ((), None))

    @cached_property
    def identity(self):
        """A digest over the canonical listing `described` writes: a bank
        taken against one machine is refused against another. Made when it
        is first asked: the listing writes out every law of the machine."""
        return hashlib.sha256(self.described().encode()).hexdigest()

    ##############################################
    # The bank and the pose

    @property
    def state(self):
        return {name: value for name, value in sorted(self.bank.items())
                if name not in self._memory}

    @property
    def time(self):
        """The instant this simulation stands at, in SECONDS from `0.0`:
        the banked clock every machine has."""
        return self.bank[CLOCK_NAME]

    @property
    def commits(self):
        return tuple(self._ring) if self._ring is not None else ()

    @property
    def stops(self):
        """The bounded ring of bounds reached `record=` asked for, and
        `()` when it asked for none. A request's own result is complete
        either way."""
        return tuple(self._stops) if self._stops is not None else ()

    def pose(self, bank=None):
        """Bind `bank` -- the simulation's own by default -- over the
        tree and render it ONCE.

        Exactly as the BUILD PATH poses a driven model outside a
        simulation: every driver and every state bound to its value. The
        clock reaches the tree only through a motor's part, whose
        carried travel is set on its law before the walk.
        """
        bank = self.bank if bank is None else bank
        for motor in self._motors:
            # What each rate has carried, from the memory and the clock:
            # the one value of a motor's part the bank does not hold.
            motor.record.law.carried = motor.carried.evaluate(bank)
        for play in self._plays:
            # Each follower where its play holds it, bound before any
            # simulate() runs, in the order of the chain.
            play.record.driven_ends[0].bind(play.value.evaluate(bank),
                                            _HELD_BINDER)
        drive_tree(self.node,
                   lambda node, path, name, declaration:
                   bank[driver_id(path, name)])

    def _posed(self, bank, marked=False):
        """Pose `bank`, and make it the simulation's only if the tree
        ACCEPTS it.

        The pose is the last step of a request, and a `Bound` the pose
        violates refuses it -- so a refused pose is a refused request,
        and atomicity has to include it. Posing the WORKING bank first
        and assigning it second is what makes that true: on a refusal
        the previous bank is posed again and the exception is re-raised,
        so the bank, the tree and the record stand exactly as they stood
        (design section 9, amended 2026-09-17). Cycle 2 is what CLIPS a
        request at a bound instead of refusing it whole.
        """
        if _COUNTS is not None:
            _count('poses')
        previous = self.bank
        with machine_marking(self.marks if marked else ()):
            # During a REQUEST this simulation is the SOLE AUTHORITY for
            # the constraints it compiled: the pose does not judge them,
            # because it judges them in a DIFFERENT ORDER of the same
            # arithmetic and an ulp of disagreement would refuse a
            # legitimate stop. It judged them itself, over the final
            # bank, before this pose. A pose that is NOT a request --
            # construction, `state=`, `restore` -- is marked by nothing
            # and judged by the enumeration, unchanged (design
            # section 10).
            try:
                self.pose(bank)
            except Exception:
                self.pose(previous)
                raise
        self.bank = bank

    ##############################################
    # Publication

    def published_names(self):
        """Every id the published block's expressions may read:
        the declared drivers, the declared states, the memory the motors
        and the plays keep, the clock and the minted OWN name.

        The set a minted name must not collide with, and the set the
        document's binding pass is given so it cannot mint one either --
        `Program.published_names`'s part, for its reason.
        """
        found = set(self.drivers) | set(self.states) | set(self._memory)
        found.add(self.own)
        found.add(CLOCK_NAME)
        return found

    def described(self):
        """The canonical listing the identity is taken of.

        A bank taken against one machine is refused against another. A
        changed RANGE changes it, through the constraint levels below, so
        a snapshot cannot be restored into a machine whose stops have
        moved; so does a changed motor or play, each listed with its ends
        and its laws or offsets, and every listing names the clock.
        """
        klass = type(self.node)
        lines = [f'root {klass.__module__}.{klass.__qualname__}']
        for identifier, declaration in sorted(self.drivers.items()):
            lines.append(f'input {identifier} dtype={declaration.dtype!r} '
                         f'scale={declaration.scale!r}')
        for identifier, declaration in sorted(self.states.items()):
            lines.append(f'state {identifier} dtype={declaration.dtype!r} '
                         f'scale={declaration.scale!r}')
        lines.append(f'clock {CLOCK_NAME}')
        for motor in self._motors:
            position = ('None' if motor.position is None
                        else _text(motor.position))
            switches = ''.join(f' | switch {written}'
                               for _op, _argument, written in motor.written)
            lines.append(f'rate {list(motor.sources)} -> {motor.target} '
                         f'position {position} '
                         f'| rate {_text(as_node(motor.skeleton))}{switches}')
        for play in self._plays:
            lines.append(f'play {play.source} -> {play.follower} '
                         f'low {float(play.low)!r} high {float(play.high)!r}')
        for relation in self.relations:
            laws = ' | '.join(_text(graph) for graph in relation.law_graphs)
            lines.append(
                f'commit {list(relation.source_ids)} -> '
                f'{list(relation.target_ids)} {relation.primitive} '
                f'{_text(relation.level)} | {laws}')
        for bounded in self.bounds:
            lines.append(f'bound {bounded.coordinate} {bounded.side} '
                         f'{_text(bounded.level)}')
        return '\n'.join(lines)

    def published(self, initial=None):
        """The projection a version 8 document carries: what COMPILE
        TIME decided about this machine, and nothing a request computes.

        `initial` is the machine's REST BANK, taken for
        `Program.published`'s symmetry and deliberately NOT published: a
        bank holds no joint coordinate, so it is every declared
        driver and every declared state at its declared default with the
        clock at zero, and every one of those numbers is already in the
        document's own `drivers` and `states` tables. Repeating a
        declaration inside the block is forbidden for the reason it is
        forbidden inside `program` (design section 4).

        Every expression slot holds a NATIVE GRAPH rather than text: the
        document's own binding pass compiles them together with the
        tree's, so a subexpression a commit law shares with the geometry
        that displays it is published ONCE and nothing carries
        producer-local `let(...)` syntax. Branch placeholders are minted
        HERE, across the whole document, because two plans naming their
        first jump alike would let the binding pass share one subtree
        between two different jump nodes.
        """
        placeholders = self._placeholders()
        return {
            'identity': self.identity,
            'clock': CLOCK_NAME,
            'own': self.own,
            'commits': [self._published_commit(relation)
                        for relation in self.relations],
            'bounds': [self._published_bound(bounded, minted)
                       for bounded, minted in zip(self.bounds, placeholders)],
            'limits': {'crossing_tolerance': _CROSSING_TOLERANCE,
                       'max_crossings': _MAX_CROSSINGS},
            'rates': [self._published_rate(motor) for motor in self._motors],
            'plays': [self._published_play(play) for play in self._plays],
        }

    def published_controls(self, initial=None):
        """The document's `controls` table: keyed and ordered by
        qualified control name, each entry's fields in a fixed order,
        `per_unit` measured on the coordinate's chain at the rest bank,
        the coordinate's declared `unit` (its text, or null) and `domain`
        (`rotational` or `translational`) beside its label, and
        `operation_span` last where the control carries one.

        `initial` is the rest bank, the simulation's own by default."""
        rest = dict(self.initial.values if initial is None else initial)
        table = {}
        for control in self.controls:
            entry = {'kind': control.kind, 'part': list(control.part)}
            if control.kind == 'button':
                entry['instruction'] = control.instruction
            else:
                entry['input'] = control.input
                entry['per_unit'] = _per_unit(self._reached, self.drivers,
                                              rest, control)
            entry['joint'] = list(control.joint)
            entry['coordinate'] = control.coordinate
            unit, domain = self._reached.declared[control.coordinate]
            entry['unit'] = unit
            entry['domain'] = domain
            entry['axis'] = [float(component) for component in control.axis]
            entry['origin'] = [float(component)
                               for component in control.origin]
            if control.span is not None:
                entry['operation_span'] = [control.span[0], control.span[1]]
            table[control.name] = entry
        return table

    def _placeholders(self):
        """One `{compiler name: published name}` map per compiled
        constraint, in constraint order and then the level's own
        postorder, under a prefix lengthened while any published id
        matches `<prefix>` followed by digits.

        `Program._placeholders`' rule, minted across the WHOLE document:
        two plans naming their first jump alike would let the binding
        pass share one subtree between two different jump nodes.
        """
        prefix = _placeholder_prefix(self.published_names())
        minted = 0
        found = []
        for bounded in self.bounds:
            mapping = {}
            if bounded.plan is not None:
                for jump in bounded.plan.jumps:
                    mapping[jump.placeholder] = f'{prefix}{minted}'
                    minted += 1
            found.append(mapping)
        return found

    def _published_bound(self, bounded, placeholders):
        """One compiled constraint, as the document carries it.

        `value` is the CHAIN -- one expression over the bank's ids,
        composed by substitution down to declared drivers and states,
        with every intermediate port composed THROUGH and never named.
        `bound` is the declared bound with its own coordinate read under
        the published OWN name and every `reads=` coordinate already
        substituted by its own chain; a NUMERIC bound publishes a
        number.

        The LEVEL is not published: it is `value - bound` on the high
        side and `bound - value` on the low side, `side` says which, and
        publishing it as well would publish the bound twice.

        `plan` is the level's jump plan in exactly the shape a published
        program's has, through the same `_published_plan` and the same
        `_renamed`, and `null` where the level carries no jump.
        `shapes` carries, per input that can move the level, the
        SKELETON's shape and one shape per published jump, aligned with
        `plan.jumps` (design section 7).
        """
        return {
            'coordinate': bounded.coordinate,
            'side': bounded.side,
            'unit': _published(bounded.unit),
            'value': bounded.chain,
            'bound': _published_bound_value(bounded.bound, self.own),
            'plan': _published_plan(
                None if bounded.plan is None
                else _renamed_plan(bounded.plan, self.own), placeholders),
            'shapes': {identifier: {
                'level': shape,
                'jumps': [jump.shape
                          for jump in bounded.plans[identifier].jumps],
            } for identifier, shape in sorted(bounded.shapes.items())},
            'node': type(bounded.node).__name__,
            'joint': bounded.joint.name,
            'description': bounded.described,
        }

    def carried_by_rates(self):
        """`(law, travel)` per motor: the law its part is posed by, and
        what the rate has carried by now as an expression over the bank,
        the memory and the clock, for a symbolic pose to read."""
        return tuple((motor.record.law, motor.carried)
                     for motor in self._motors)

    def held_by_plays(self):
        """`(end, follower, binder)` per play, in the order of its chain:
        the follower's end, where the play holds it as an expression over
        the bank and the memory, and the binder that holds it."""
        return tuple((play.record.driven_ends[0], play.value, _HELD_BINDER)
                     for play in self._plays)

    def _published_rate(self, motor):
        """One `rate=` relation, as the document carries it.

        `sources` in written order, the part itself among them where the
        rate switches on it; `coordinate`, the part's qualified id, which
        no published expression reads: the part is read through where the
        motor stands. `position` is the position law over the sources,
        or `null`; `rate`, the rate law with each switch standing as its
        branch's memory id. `memory` names the ids the simulation keeps
        in the bank for it: what the rate has carried, the instant of the
        last capture, the rate then, and one branch per switch, in the
        order of `switches`. `travel` is what the rate has carried by
        now, `carried + (time - since) * (rate then + rate now) / 2`:
        the part's placement is the position plus this, and an input
        read only inside it is not read by the part's position.

        Each switch publishes its `primitive`, its `level` with the part
        read through where the motor stands, the `branch` it keeps and,
        per input that can move the level, its shape: where `shapes` is
        empty, only an event's write moves it, and it is not located.
        `shapes` of the entry is the rate's shape in each input it reads
        that a signal moves; a rate glides exactly while it is `affine`
        in every input gliding.

        `description` is the relation as written and `stated_by` the
        class that stated it, and each switch's `written` is the switch
        as written: what this simulation's refusals name them by, so a
        consumer's refusal names what a reader finds in the model.
        """
        located = {capture.index: capture for capture in self._captures
                   if capture.motor is motor}
        switches = []
        for index, (jump, branch) in enumerate(zip(motor.jumps,
                                                   motor.branch_ids)):
            capture = located.get(index)
            switches.append({
                'primitive': jump.primitive,
                'level': GraphValue(as_node(jump.argument)),
                'branch': branch,
                'shapes': ({} if capture is None else
                           {identifier: one.shape for identifier, one
                            in sorted(capture.jumps.items())}),
                'written': motor.written[index][2],
            })
        skeleton = as_node(motor.skeleton)
        return {
            'sources': list(motor.sources),
            'coordinate': motor.target,
            'position': (None if motor.position is None
                         else GraphValue(motor.position)),
            'rate': GraphValue(skeleton),
            'memory': {'carried': motor.carried_id,
                       'since': motor.since_id,
                       'rate': motor.rate_id,
                       'branches': list(motor.branch_ids)},
            'travel': GraphValue(as_node(motor.carried)),
            'switches': switches,
            'shapes': {identifier: (_shape_of(
                _standing_except(skeleton, identifier)) or 'curved')
                for identifier in sorted(motor.reads)
                if identifier in self.drivers},
            'description': motor.described,
            'stated_by': motor.stated_by,
        }

    def _published_play(self, play):
        """One `Play(low, high)` relation, as the document carries it:
        its source and its follower by qualified id, its two offsets,
        and `held`, the id under which the simulation keeps where the
        follower was held at the last capture. The follower stands at
        `max(source - high, min(held, source - low))`, its source the
        follower of the play before it in a chain. `rest` is where the
        follower stands where the machine is built, where `held` starts:
        the model's own value, which nothing else in the document
        carries. `description` and `stated_by` name the relation as a
        commit's do."""
        return {
            'source': play.source,
            'follower': play.follower,
            'low': float(play.low),
            'high': float(play.high),
            'held': play.held_id,
            'rest': self._rest[play.held_id],
            'description': play.described,
            'stated_by': play.stated_by,
        }

    def _published_sources(self, relation):
        """The sources of one committing relation, in written order. In
        the place of a part the tree's own laws place stand the inputs,
        states and motors' parts its place is reckoned from, since the
        document names no such part elsewhere."""
        known = {*self.drivers, *self.states, *relation.parts}
        found = {}
        for identifier in relation.source_ids:
            graph, _value = relation.placed.get(identifier, (None, None))
            found.update(dict.fromkeys(
                (identifier,) if graph is None
                else sorted(free_names(graph) & known)))
        return list(found)

    def _published_commit(self, relation):
        """One committing relation, as the document carries it.

        `sources` is in WRITTEN ORDER, a part the tree's laws place as
        what it is reckoned from; a consumer reads them by NAME. `at` is ONE jump node and its LEVEL QUANTITY,
        whose surfaces and branch the published jump vocabulary already
        defines -- no key is added for them, exactly as the running
        document adds none. `law` is one expression per target, aligned
        with `targets`. `shapes` carries what compile time decided per
        INPUT THAT CAN MOVE the level; an input absent from it cannot
        move the level at all and is not examined for it (design
        section 6).

        The published set is the inputs whose shape is `affine` or
        `kinked`, which is NOT literally `jumps`' key set: `_compiled`
        classifies EVERY driver among the sources, and a driver the
        level does not read at all classifies `constant`. `moves_with`
        therefore answers True for such a driver and the request path
        is untouched -- it locates no crossing on a level that cannot
        move. Publishing a `constant` entry would state a third value
        the export capability does not admit, and would tell a consumer
        to examine a relation that can never fire.
        """
        return {
            'sources': self._published_sources(relation),
            'targets': list(relation.target_ids),
            'at': {'primitive': relation.primitive,
                   'level': GraphValue(relation.level)},
            'law': [_published_law(_through_parts(graph, relation.parts,
                                                  relation.placed))
                    for graph in relation.law_graphs],
            'shapes': {identifier: jump.shape
                       for identifier, jump
                       in sorted(relation.jumps.items())
                       if jump.shape in ('affine', 'kinked')},
            'description': relation.described,
            'stated_by': relation.stated_by,
        }

    ##############################################
    # Session setup

    def snapshot(self):
        return MachineSnapshot(self.model, self.bank, self)

    def restore(self, snapshot):
        if not isinstance(snapshot, MachineSnapshot):
            raise TypeError(
                f'restore() takes a snapshot taken by sim.snapshot(), not '
                f'{snapshot!r}.')
        if snapshot._over is not self and snapshot.identity != self.identity:
            # The model string lists every bank id; print it once when
            # the two agree, so a machine whose range or law moved under
            # the same ids is not described twice over.
            where = (
                f'{snapshot.model}, and this simulation runs the same '
                f'model with another identity'
                if snapshot.model == self.model
                else f'{snapshot.model}, and this simulation runs '
                f'{self.model}')
            raise ValueError(
                f'that snapshot was taken over {where}: the snapshot is of '
                f'the machine {snapshot.identity}, this simulation of '
                f'{self.identity}. A snapshot restores into the machine '
                f'it was taken from: its drivers, its states and its '
                f'relations are what its bank means.')
        standing = self.bank
        restored = dict(snapshot.values)
        # A snapshot carries no signal, so whatever glided when it was
        # taken stands from here on: a motor whose rate there is not the
        # rate it was captured with was gliding, and is captured where
        # the glide ends. Its part stands where it stood.
        gliding = [motor for motor in self._motors
                   if motor.skeleton.evaluate(restored)
                   != restored[motor.rate_id]]
        if gliding:
            restored.update(_captured(gliding, restored, restored,
                                      restored[CLOCK_NAME]))
        self._posed(restored)
        # The pose took the snapshot: every signal on its way ends where
        # its input stood, and the next run reports it `cancelled` if a
        # run listed it on its way; the records begin again. A refused
        # pose raised above and left the signals and the records as they
        # were.
        for input_id, signal in self._signals.items():
            signal.ended('cancelled', standing[input_id])
            if signal.listed:
                self._replaced[input_id] = signal
        self._signals = {}
        if self._ring is not None:
            self._ring.clear()
            self._stops.clear()

    def reset(self):
        self.restore(self.initial)

    def kept(self):
        """What a run changes, kept so that `put_back` can return the
        machine to it: the bank, the signals on their way and every
        signal's outcome so far and whether a run has listed it, the
        signals replaced and not yet reported, and the records."""
        signals = [*self._signals.values(), *self._replaced.values()]
        rings = (None if self._ring is None
                 else (tuple(self._ring), tuple(self._stops)))
        return (dict(self.bank), dict(self._signals), dict(self._replaced),
                [(signal, signal.status, signal.reached, signal.listed)
                 for signal in signals], rings)

    def put_back(self, kept):
        """The machine as `kept` found it, posed again: a run refused
        after pieces of it had stood changes nothing."""
        bank, signals, replaced, outcomes, rings = kept
        with machine_marking(self.marks):
            # The pose the bank had when it was kept, judged as it was
            # judged then: by this simulation, over its own constraints.
            self.pose(bank)
        self.bank = bank
        self._signals = signals
        self._replaced = replaced
        for signal, status, reached, listed in outcomes:
            signal.status = status
            signal.reached = reached
            signal.listed = listed
        if rings is not None:
            self._ring.clear()
            self._ring.extend(rings[0])
            self._stops.clear()
            self._stops.extend(rings[1])

    ##############################################
    # Signals, and runs that let time pass

    def signal(self, input_id, to=None, by=None, duration=None):
        """Send one signal: `input_id` carried straight from where it
        stands now to `to`, or by `by`, both in design units, over
        `duration` seconds of machine time, one unless told.

        A name that is a declared instruction sends the signals the
        instruction states, together, each over its declared duration;
        such a signal takes no `to`, `by` or `duration` of its own.

        Nothing moves, nothing is committed and nothing is posed: the
        signal starts at the instant the clock stands at, and only a run
        lets its time pass. A signal on an input that has one on its way
        replaces it, from where the input stands. Everything refused is
        refused here, changing nothing.
        """
        named = self.instructions.get(input_id)
        if named is not None:
            sent = self._named(input_id, named[1], named[2],
                               to=to, by=by, duration=duration)
        else:
            sent = [self._prepared(input_id, to, by, duration)]
        self._refuse_moving_together(sent)
        now = self.bank[CLOCK_NAME]
        for identifier, declaration, origin, target, seconds in sent:
            replaced = self._signals.pop(identifier, None)
            if replaced is not None:
                replaced.ended('cancelled', origin)
                if replaced.listed:
                    self._replaced[identifier] = replaced
            self._signals[identifier] = _Signal(
                identifier, origin, now, target, now + seconds,
                getattr(declaration, 'scale', None))

    def checked(self, input_id, to=None, by=None, duration=None):
        """Refuse, changing nothing, what `signal` would refuse of these
        words whatever else is on its way: the name, the words and the
        duration."""
        named = self.instructions.get(input_id)
        if named is not None:
            self._named(input_id, named[1], named[2], to=to, by=by,
                        duration=duration)
        else:
            self._prepared(input_id, to, by, duration)

    def _prepared(self, input_id, to, by, duration, asked=None):
        """One signal, checked and converted: its input, the input's
        declaration, where it starts, its native target and its
        duration in seconds. `asked` is how a refusal names what was
        written, the signal's own words by default."""
        declaration = self._signalled(input_id)
        asked = asked or f"signal('{input_id}', ...)"
        if (by is None) == (to is None):
            raise ValueError(
                f'{asked} states exactly one of by= (how far to carry the '
                f'input) and to= (where to carry it), both in design '
                f'units; got by={by!r} and to={to!r}.')
        if duration is None:
            duration = 1.0
        elif (isinstance(duration, bool) or not isinstance(duration, Real)
              or not math.isfinite(duration) or duration < 0):
            raise ValueError(
                f'{asked} gives duration={duration!r}: a duration is a '
                f'finite number of seconds of machine time, zero or more; '
                f'one second where none is given.')
        if duration == 0:
            part = self._placed().get(input_id)
            if part is not None:
                raise ValueError(
                    f"{asked} gives duration=0, and the position of "
                    f"'{part}' reads '{input_id}': nothing moves in zero "
                    f'time. Give the signal a duration; a signal of zero '
                    f'duration is for an input that only triggers events.')
        origin = self.bank[input_id]
        target = (declaration.native(to) if to is not None
                  else origin + declaration.native(by))
        return input_id, declaration, origin, target, float(duration)

    def _placed(self):
        """Every input a part's position reads, each with the first part,
        by its path in the tree, whose position reads it: derived once,
        the first time it is asked, from the symbolic pose the build path
        renders."""
        if self._positions is None:
            found = _position_reads(self.node, self)
            for play in self._plays:
                # The follower of a play the input's chain carries: posed
                # by this simulation, and not read off the build path.
                found.setdefault(play.origin, play.part)
            self._positions = found
        return self._positions

    def _named(self, name, path, instruction, to, by, duration):
        """The signals the instruction `name` states, each checked and
        converted: a `targets=` entry as a signal `to=` that target, a
        `by=` entry as a signal `by=` that travel, each over the
        instruction's declared duration in machine seconds."""
        words = [f'{word}={value!r}' for word, value
                 in (('to', to), ('by', by), ('duration', duration))
                 if value is not None]
        if words:
            raise named_signal_words(name, words)
        stated = (instruction.by if instruction.relative
                  else instruction.targets)
        sent = []
        for driver_name, amount in stated.items():
            identifier = '.'.join(path + (driver_name,))
            asked = f"signal('{name}'), the instruction's signal on " \
                f"'{identifier}',"
            if instruction.relative:
                sent.append(self._prepared(identifier, None, amount,
                                           instruction.duration, asked))
            else:
                sent.append(self._prepared(identifier, amount, None,
                                           instruction.duration, asked))
        return sent

    def _signalled(self, input_id):
        """The declaration of the ONE input a signal may name: a declared
        driver, refused by name otherwise."""
        if input_id == CLOCK_NAME:
            raise ValueError(
                f"signal('{CLOCK_NAME}', ...) names this machine's clock, "
                f'and the clock is not a signal: sim.run(seconds) lets '
                f'machine time pass, and nothing else moves it.')
        try:
            return self.drivers[input_id]
        except KeyError:
            pass
        if input_id in self.states:
            raise ValueError(
                f"signal('{input_id}', ...) names a State. A state is "
                f'written by the machine at an event, through the '
                f'committing relation that names it as a target, and a '
                f'signal carries an INPUT: name the input whose motion '
                f'the event is located on.')
        inputs = ', '.join(sorted(self.drivers)) or 'none'
        instructions = ', '.join(self.instruction_names) or 'none'
        raise ValueError(
            f"signal('{input_id}', ...) names nothing "
            f'{type(self.node).__name__} declares: a signal names a '
            f'declared input or a declared instruction by its qualified '
            f"name -- a joint coordinate's value comes from the pose the "
            f'inputs and the states produce, never from a signal. '
            f'Declared inputs: {inputs}; instructions: {instructions}.')

    def _refuse_moving_together(self, sent):
        """Refuse, before anything is sent, signals that would move
        together names a level cannot be located along.

        Signals of zero duration move together on a piece of their own,
        before the clock starts; the others move with each other and
        with the clock. On a timed piece an event level that reads
        several moving names is located along all of them and landed in
        the clock, so it must be straight in them together; on the
        piece of zero duration there is no clock to land in, and a level
        reading two of its names is refused. A bound is located the
        same way: along the names of it that move together, and its
        skeleton may also be of degree two in them.
        """
        inputs = {input_id for input_id, *_rest in sent}
        timed = {name for name, signal in self._signals.items()
                 if name not in inputs and signal.ends > signal.began}
        sudden = {name for name, signal in self._signals.items()
                  if name not in inputs and signal.ends == signal.began}
        for input_id, _declaration, _origin, _target, seconds in sent:
            (timed if seconds > 0 else sudden).add(input_id)
        if CLOCK_NAME in self._read:
            timed.add(CLOCK_NAME)
        asked = ', '.join(f"signal('{input_id}', ...)" for input_id in
                          sorted(inputs))
        self._refuse_gliding_rates(timed - {CLOCK_NAME}, inputs, asked)
        for moving, timing in ((timed, True), (sudden, False)):
            if len(moving) < 2 or not inputs & moving:
                continue
            for relation, reads in zip(self._located, self._reads):
                names = reads & moving
                if not timing:
                    # A motor's rate carries nothing while the clock
                    # stands.
                    names = names - relation.rated
                if len(names) < 2 or not names & inputs:
                    continue
                listed = ', '.join(sorted(names))
                if not timing:
                    raise MachineError(
                        f'{relation.described}: its event level reads '
                        f'{listed}, which signals of zero duration would '
                        f'move together before the clock starts, where an '
                        f'event is located on one moving name. {asked} is '
                        f'refused and nothing changed: give one of them a '
                        f'duration.')
                if relation.joint(names) is None:
                    raise MachineError(
                        f'{relation.described}: its event level '
                        f'{_text(relation.shown)} reads {listed}, and curves '
                        f'when they move together.{_through(relation, names)} '
                        f'An event is SOLVED and never searched, so a level '
                        f'read by names that move together must be straight '
                        f'in them together, or of degree two. {asked} is '
                        f'refused and nothing changed: let the other signal '
                        f'arrive first.')
            for bounded in self.bounds:
                names = frozenset(bounded.plans) & moving
                if len(names) < 2 or not names & inputs:
                    continue
                listed = ', '.join(sorted(names))
                if not timing:
                    raise MachineError(
                        f'{bounded.described}: its level reads {listed}, '
                        f'which signals of zero duration would move '
                        f'together before the clock starts, where a stop is '
                        f'located on one moving name. {asked} is refused '
                        f'and nothing changed: give one of them a duration.')
                if bounded.together(names) is None:
                    raise MachineError(
                        f'{bounded.described}: its level '
                        f'{_text(bounded.level)} reads {listed}, and curves '
                        f'when they move together, or carries a jump whose '
                        f'argument does. A stop is SOLVED and never '
                        f'searched. {asked} is refused and nothing changed: '
                        f'let the other signal arrive first.')

    def _refuse_gliding_rates(self, gliding, inputs, asked):
        """Refuse a signal that would make a motor's rate glide other
        than straight: what a rate carries between two captures is the
        trapezoid, which is right to the last bit only while the rate is
        straight in time, and
        signals move their inputs on straight lines, so the rate must be
        straight in every input of it that glides."""
        for motor in self._motors:
            names = motor.reads & gliding
            if not names or not names & inputs:
                continue
            skeleton = as_node(motor.skeleton)
            if _shape_of(_standing_except_all(skeleton, names)) in (
                    'constant', 'affine'):
                continue
            listed = ', '.join(sorted(names))
            if len(names) > 1 and _degree(skeleton, names) == 2:
                why = (f'multiplies {listed}, which would glide together, '
                       f'so it curves in time')
            else:
                why = f'curves as {listed} glide{"s" if len(names) == 1 else ""}'
            raise MachineError(
                f'{motor.described}: its rate {_text(skeleton)}, of the '
                f'sources {", ".join(motor.sources)}, {why}, and what a rate '
                f'carries is the trapezoid, right only while the rate is '
                f'straight in time. '
                f'{asked} is refused and nothing changed: let the other '
                f'signal arrive first, or switch the input in zero time.')

    def run(self, seconds):
        """Let `seconds` of machine time pass, as ONE request over a
        path in time.

        The path runs from the instant the bank stands at to that
        instant plus `seconds`; along it the clock and every input with
        a signal on its way move together, and every other bank value
        stands. It is piecewise straight, breaking where a signal
        arrives and where a stop halts one; signals of zero duration
        move first, along a piece of their own at the standing clock.
        Everything a request does -- the clip, exact events, the
        far-side landing, synchronous reads, path order, atomicity, one
        pose at the end -- is done piece by piece, unchanged.
        """
        self.checked_seconds(seconds)
        return self.run_to(self.bank[CLOCK_NAME] + seconds,
                           f'the run sim.run({seconds!r})')

    def checked_seconds(self, seconds):
        """`seconds` as a run takes them, or refused naming the instant
        the machine stands at."""
        if (isinstance(seconds, bool) or not isinstance(seconds, Real)
                or not math.isfinite(seconds) or seconds < 0):
            raise ValueError(
                f'sim.run({seconds!r}): a run lets a finite number of '
                f'seconds of machine time pass, zero or more, and this '
                f'machine stands at {self.bank[CLOCK_NAME]!r} seconds. Time '
                f'never runs backwards: restore a snapshot taken at an '
                f'earlier instant to stand there again.')
        return seconds

    def run_to(self, end, asked, fired=None):
        """Run from the instant the machine stands at to the instant
        `end`, as ONE request; `asked` is how a refusal names the run.

        `fired` keeps, per relation by identity, where its last event
        was and how many it has fired in a row with no time passing
        between (`_settling`), and is given by a caller running ONE run
        in consecutive pieces, so a machine that never settles is
        judged over the whole of it."""
        _enter()
        if _COUNTS is not None:
            _count('requests')
        origin = self.bank[CLOCK_NAME]
        signals = dict(self._signals)
        levels = [_Level(bounded, self.bank) for bounded in self.bounds]
        path = self._path(levels, signals, origin, end)
        #: Every constraint reading a state an event of this run has
        #: changed, by its place in `levels`, as it reads since; and where
        #: the rest of the path first meets one: the piece, by its place in
        #: `path`, and the stop (`_clip_piece`).
        after = {}
        cut = None
        working = dict(self.bank)
        commits = []
        fired = {} if fired is None else fired
        if self._memorised:
            # A motor whose rate reads an input a signal starts to carry
            # here is captured here, where the rate's course changes, and
            # so is a play whose chain that input starts.
            self._capture(working, working, origin, inputs=path[0].ending | {
                input_id for input_id, signal in signals.items()
                if signal.began == origin})
        # An event may cut short the path ahead of the machine, so each
        # piece is read off it when the machine comes to it.
        at = 0
        while at < len(path):
            piece = path[at]
            first = piece.first
            last = _reached(path, at, cut)
            # A piece of no duration: signals of zero duration carried
            # at the standing clock.
            timeless = first[CLOCK_NAME] == piece.last[CLOCK_NAME]
            point = dict(first)
            working.update(point)
            while point != last:
                events = self._next_events(working, first, point, last)
                if not events:
                    break
                resume = None
                changed = set()
                for index, (landed, name, landing, firing) in enumerate(
                        events):
                    if index:
                        # A crossing at the same instant, landed in a
                        # later name: it reads what the earlier events
                        # committed, so it fires only where its own level
                        # still rises there over the bank they left.
                        firing = [relation for relation in firing
                                  if self._still(relation, working, first,
                                                 point, last, name, landing)]
                        if not firing:
                            continue
                    if resume is not None:
                        # Every name an earlier event at this instant
                        # landed in stands at its own landing.
                        landed = dict(landed)
                        landed.update(resume)
                        landed[name] = landing
                    # SYNCHRONOUS reads, at the event's own instant: every
                    # input moving on this piece is read where it stands
                    # there, and every state as it stood before the event.
                    at_event = dict(working)
                    at_event.update(landed)
                    staged = {}
                    writers = {}
                    for relation in firing:
                        _settling(fired, relation, landed[CLOCK_NAME], name,
                                  landing, asked, timeless)
                        written = relation.commit(at_event, name, landing)
                        for identifier in written:
                            first_writer = writers.get(identifier)
                            if first_writer is not None:
                                raise _two_answers(identifier, first_writer,
                                                   relation, name, landing)
                            writers[identifier] = relation
                        staged.update(written)
                    changed.update(identifier for identifier, value
                                   in staged.items()
                                   if value != working[identifier])
                    working.update(landed)
                    working.update(staged)
                    if self._memorised:
                        # A motor whose rate switched here, or reads a
                        # state written here: what it carried read
                        # before the event, its rate after.
                        switched = {relation.motor for relation in firing
                                    if relation.motor is not None}
                        self._capture(at_event, working, landed[CLOCK_NAME],
                                      written=staged, switched=switched)
                    events = [relation for relation in firing
                              if relation.motor is None]
                    if events:
                        if _COUNTS is not None:
                            _count('events')
                        commits.append(Commit(
                            [relation.described for relation in events],
                            dict(staged), landed[CLOCK_NAME],
                            {input_id: landed[input_id]
                             for input_id in piece.moving}))
                    # The path resumes from every name's own landing,
                    # so no event fired at this instant can fire again.
                    resume = dict(landed)
                point = resume
                working.update(point)
                if not changed.isdisjoint(self._bound_states):
                    cut = self._read_again(changed, levels, after, working,
                                           path, at, point, cut)
                    last = _reached(path, at, cut)
            if cut is not None and cut[0] == at:
                cut = self._cut_short(levels, after, path, cut, signals, end)
                piece = path[at]
            working.update(piece.last)
            if at and piece.ending and self._memorised:
                # A signal arrived or was halted where the piece ends:
                # the motors whose rates read its input are captured, and
                # the plays whose chain it starts.
                self._capture(working, working, piece.last[CLOCK_NAME],
                              inputs=piece.ending)
            at += 1
        self._judged(levels, working, asked)
        self._posed(working, marked=True)
        # The run stands: what became of each signal is written now, and
        # not before, so a refused run leaves every signal on its way.
        stops = [stop for piece in path for stop in piece.stops]
        halted = {input_id: where for piece in path
                  for input_id, where in piece.halted.items()}
        outcomes = []
        for signal in self._replaced.values():
            outcomes.append(_Outcome(signal.input, signal.admitted(working),
                                     signal.status, signal))
        self._replaced = {}
        for input_id, signal in signals.items():
            signal.listed = True
            if input_id in halted:
                signal.ended('blocked', halted[input_id])
                del self._signals[input_id]
            elif signal.ends <= end:
                signal.ended('completed', signal.target)
                del self._signals[input_id]
            outcomes.append(_Outcome(input_id, signal.admitted(working),
                                     signal.status, signal))
        if self._ring is not None:
            self._ring.extend(commits)
            self._stops.extend(stops)
        return Run(origin, working[CLOCK_NAME], commits, stops, outcomes)

    def _capture(self, before, after, instant, inputs=(), written=(),
                 switched=()):
        """Capture into `after`, at `instant`, every motor whose rate's
        course changes there: whose rate reads an input of `inputs`, a
        signal on which starts, arrives or is halted there; whose rate or
        switches read a state of `written`, which an event wrote there;
        or which `switched` there. What each carried is read from
        `before`, its branches and its rate from `after`. Every play
        whose chain an input of `inputs` starts is held there, where its
        follower stands in `before`."""
        hit = [motor for motor in self._motors
               if motor in switched or not motor.reads.isdisjoint(inputs)
               or not (motor.reads | motor.switches).isdisjoint(written)]
        if hit:
            after.update(_captured(hit, before, after, instant))
        # A play is held where its follower stands, read from `before`:
        # its source changes course only where a signal on the chain's
        # input starts, arrives or is halted.
        held = {play.held_id: play.value.evaluate(before)
                for play in self._plays if play.origin in inputs}
        after.update(held)

    def _path(self, levels, signals, origin, end):
        """A run's path as straight pieces, in order (`_Piece`), the
        first of them the point it starts at, with no travel. Broken
        where a signal of zero duration has been carried, where a signal
        arrives and where a stop halts one. Every stop is located here
        over the bank as the run found it and before the first event; an
        event that changes what one reads cuts the rest of the path short
        where the stop then stands (`_cut_short`)."""
        motions = dict(signals)
        point = {CLOCK_NAME: origin}
        for input_id in motions:
            point[input_id] = self.bank[input_id]
        path = [_Piece(point, point, ())]
        sudden = [signal for signal in motions.values()
                  if signal.ends == signal.began]
        if sudden:
            target = dict(point)
            for signal in sudden:
                target[signal.input] = signal.target
            before = set(motions)
            point = self._piece(levels, point, target, motions, path)
            for signal in sudden:
                motions.pop(signal.input, None)
            path[-1].ending |= before - set(motions)
        self._timed_path(levels, motions, point, end, path)
        return path

    def _timed_path(self, levels, motions, point, end, path):
        """The path from `point` to the instant `end` with the signals of
        `motions` on their way, added to `path` piece by piece."""
        instant = point[CLOCK_NAME]
        while instant < end:
            boundary = end
            for signal in motions.values():
                if instant < signal.ends < boundary:
                    boundary = signal.ends
            target = {CLOCK_NAME: boundary}
            for input_id in point:
                if input_id != CLOCK_NAME:
                    signal = motions.get(input_id)
                    target[input_id] = (point[input_id] if signal is None
                                        else signal.at(boundary))
            before = set(motions)
            point = self._piece(levels, point, target, motions, path)
            instant = point[CLOCK_NAME]
            _arrived(motions, instant)
            path[-1].ending |= before - set(motions)

    def _piece(self, levels, point, target, motions, path):
        """One straight piece from `point` toward `target`, clipped at
        the first stop on it and added to `path` where it has any travel:
        the inputs its stops halt are taken out of `motions`, and the
        point the piece ends at is returned."""
        moving = tuple(motions)
        reached = self._clip_piece(levels, point, target) if levels else None
        landed = target if reached is None else reached[0]
        if landed != point:
            path.append(_Piece(point, landed, moving))
        if reached is not None:
            path[-1].halt(reached, motions)
        return landed

    def _read_again(self, changed, levels, after, working, path, at, point,
                    cut):
        """An event at `point`, on the piece `at` of `path`, has changed
        the states `changed`, and `working` holds what it left: each
        constraint that reads one is read again, into `after`. Returns
        where the rest of the path first meets one so read, or None; `cut`
        is that place as it was before the event."""
        fresh = {index: level.after(working)
                 for index, level in enumerate(levels)
                 if not changed.isdisjoint(level.bounded.names)}
        after.update(fresh)
        # Where the path met none of them, those that read nothing of what
        # changed are still not met.
        return self._first_met(fresh if cut is None else after, path, at,
                               point)

    def _first_met(self, after, path, at, point):
        """Where the path from `point`, on its piece `at`, first meets a
        constraint of `after`: the piece, by its place in `path`, and the
        stop (`_clip_piece`). None where it meets none."""
        for index in range(at, len(path)):
            piece = path[index]
            stop = self._clip_piece(list(after.values()),
                                    point if index == at else piece.first,
                                    piece.last)
            if stop is not None:
                return index, stop
        return None

    def _cut_short(self, levels, after, path, cut, signals, end):
        """The machine has come to `cut`, a stop as an event of this run
        left it: `path` ends there and is continued as it is after any
        stop, with the signals not halted. Returns where the path so
        continued first meets a constraint of `after`, or None.

        A stop located over the bank the run started from stays where it
        is: what an event changes halts a signal sooner, never later."""
        at, stop = cut
        landed = stop[0]
        piece = path[at]
        motions = {input_id: signals[input_id] for input_id in piece.moving}
        path[at:] = [_Piece(piece.first, landed, piece.moving)]
        path[at].halt(stop, motions)
        _arrived(motions, landed[CLOCK_NAME])
        path[at].ending |= set(piece.moving) - set(motions)
        self._timed_path(levels, motions, landed, end, path)
        return self._first_met(after, path, at, landed)

    def _clip_piece(self, levels, point, target):
        """The earliest stop on one straight piece: the point it halts
        the piece at, each constraint met there with the moving names it
        reads and the values it read at the landing, and the inputs
        halted -- every moving input the met levels read. A constraint
        reading one moving input is landed in it; one reading several is
        landed in the clock. `None` where the piece is clear.

        The point is one instant (`_halted`): every stop whose landing it
        is at is met there, and no level is above its limit at it, those
        several inputs move included (`_drawn_back`)."""
        moving = [name for name in target
                  if name != CLOCK_NAME and target[name] != point[name]]
        found = []
        together = []
        for level in levels:
            bounded = level.bounded
            names = [name for name in moving if bounded.moves_with(name)]
            if not names:
                continue
            values = dict(level.values)
            for read in bounded.names:
                if read in point:
                    values[read] = point[read]
            if len(names) == 1:
                name, = names
                reached = bounded.clip(values, name, point[name],
                                       target[name] - point[name],
                                       target[name], level.threshold,
                                       timed=(target[CLOCK_NAME]
                                              != point[CLOCK_NAME]))
                if reached is None:
                    continue
                fraction, landing = reached
                landed = _derived(point, target, name, landing)
                along = landing if target[name] > point[name] else -landing
            else:
                together.append((level, names, values))
                reached = bounded.clip_joint(values, point, target, names,
                                             level.threshold)
                if reached is None:
                    continue
                fraction, instant = reached
                landed = _at_instant(point, target, instant)
                name, along = CLOCK_NAME, instant
            held = dict(values)
            for read in names:
                held[read] = landed[read]
            found.append((fraction, name, along, landed,
                          (level, names, held)))
        if not found:
            return None
        first = min(found, key=lambda entry: entry[0])[1]
        # Two stops landed in one name are told apart by where each
        # landed: their fractions of the piece may round to one number.
        landed = min((entry for entry in found if entry[1] == first),
                     key=lambda entry: entry[2])[3]
        landed = _halted(landed, first, found, target)
        met = [stop for _fraction, _name, _along, own, stop in found
               if all(landed[read] == own[read] for read in stop[1])]
        settled = [level for level, _read, _held in met]
        if _exceeded([entry for entry in together
                      if entry[0] not in settled], landed):
            landed, met = _drawn_back(together, point, landed, met)
        names = sorted({name for _level, read, _held in met for name in read})
        return landed, met, names

    def _next_events(self, bank, first, point, end):
        """The events that come first on the rest of one straight piece of
        a run, from `point` to `end`, as `(landed, name, landing,
        firing)`: the whole path point each landed at, the name it landed
        in, its landing, and every relation that fires there.

        A relation none of whose moving names moves is not located, and
        a piece along which only the clock moves examines no relation
        unless one reads the part of a motor that turns. A relation whose
        level reads ONE moving name is located by its own `next_event` on
        that name and landed in it, so a run with one signal locates what
        today's request of the same travel does; one whose level reads
        several is located along all of them and landed in the clock.
        The landed point is derived from the piece's own `first` point,
        so the instant of an event does not depend on how many came
        before it, and no name of it stands behind `point`.

        Two relations are one event exactly when they landed in the same
        name on the same float. The event that comes first is the one
        whose landing comes first along the path, compared in the name
        where both landed in one, and by instant otherwise. Crossings at
        that same instant landed in OTHER names are further events, in
        the order the bank lists their names (sorted, as `sim.state`
        lists it), so declaration order is never observable.
        """
        moving = [name for name in end if end[name] != point[name]]
        if moving == [CLOCK_NAME] and not any(
                self._turning(motor, bank) for motor in self._read_motors):
            return []
        earliest = None
        landings = {}
        for relation in self._located:
            if _COUNTS is not None:
                _count('relations_examined')
            found = self._locate(relation, bank, first, point, end, moving)
            if found is None:
                continue
            name, landing, landed = found
            landings[id(relation)] = found
            if earliest is None or _sooner(
                    name, landing, landed, earliest, point, end):
                earliest = found
        if earliest is None:
            return []
        instant = earliest[2][CLOCK_NAME]
        groups = {}
        for relation in self._located:
            found = landings.get(id(relation))
            if found is None:
                continue
            name, landing, landed = found
            if (name, landing) == earliest[:2] or (
                    name != earliest[0] and landed[CLOCK_NAME] == instant):
                groups.setdefault((name, landing), (landed, []))[1].append(
                    relation)
        return [(landed, name, landing, firing)
                for (name, landing), (landed, firing)
                in sorted(groups.items(), key=lambda item: item[0][0])]

    def _turning(self, motor, bank):
        """Whether the part `motor` moves can be carried as the clock runs
        on from `bank`. The rate is captured wherever its course changes,
        so with no signal on its way that moves an input it reads, the
        rate kept is the rate now, and one of zero carries nothing."""
        return bank[motor.rate_id] != 0.0 or any(
            signal.target != signal.origin and signal.input in motor.reads
            for signal in self._signals.values())

    def _locate(self, relation, bank, first, point, end, moving):
        """Where `relation` next fires on the rest of one piece, as
        `(name, landing, landed)`, or None: located in the one moving
        name its level reads, or along every moving name it reads and
        landed in the clock."""
        names = [name for name in moving if name in relation.jumps]
        if relation.rated and CLOCK_NAME not in moving:
            # Read only through a motor's rate: while the clock stands
            # nothing it carries changes.
            names = [name for name in names if name not in relation.rated]
        if not names:
            return None
        if len(names) > 1:
            names = [name for name in names
                     if relation.jumps[name].shape != 'constant']
            if not names:
                return None
        if len(names) == 1:
            name, = names
            found = relation.next_event(bank, name, point[name],
                                        end[name] - point[name], end[name])
            if found is None:
                return None
            _where, landing = found
            return name, landing, _onward(
                _derived(first, end, name, landing), point, end)
        found = relation.next_event_joint(bank, first, point, end, names)
        if found is None:
            return None
        _where, landing = found
        return CLOCK_NAME, landing, _onward(
            _at_instant(first, end, landing), point, end)

    def _still(self, relation, bank, first, point, end, name, landing):
        """Whether `relation`, located at `landing` in `name` over the
        bank its piece resumed with, is located there again over `bank`,
        which events at the same instant have since written."""
        moving = [other for other in end if end[other] != point[other]]
        found = self._locate(relation, bank, first, point, end, moving)
        return found is not None and found[:2] == (name, landing)

    ##############################################
    # The clip, and the judgement that closes a request

    def _judged(self, levels, bank, asked):
        """Every compiled constraint, over the bank the request ends at.

        Made BEFORE the tree is posed, so a refused request never poses
        at all and cycle 1's atomicity is untouched.
        """
        for level in levels:
            bounded = level.bounded
            held = {name: bank[name] for name in bounded.names}
            held[_OWN] = level.values[_OWN]
            if bounded.level.evaluate(held) > level.threshold:
                raise _commit_out_of_range(level, held, asked)


##############################################
# Motors: parts a `rate=` relation moves

#: The prefix the ids of the memory a motor keeps are minted under.
_MEMORY = '_rate'


def _memory_prefix(taken, base=_MEMORY):
    """`base`, `_MEMORY` unless told, lengthened by a leading underscore
    for as long as some id of `taken` starts with it: no id minted under
    it can then be one the machine declares."""
    prefix = base
    while any(name.startswith(prefix) for name in taken):
        prefix = '_' + prefix
    return prefix


def _replaced_nodes(root, mapping):
    """`root` with the NODES of `mapping`, by identity, replaced by the
    subtrees they map to."""
    replaced = {}
    for node in postorder([root]):
        if node in mapping:
            replaced[node] = mapping[node]
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(node.kind, node.op, children,
                                                node.text)
    return replaced.get(root, root)


class _Motor:
    """One `rate=` relation, compiled against one tree.

    The rate law is applied once to a symbol per source; each of its
    jump nodes is a BRANCH the simulation keeps, so between two
    captures the rate is the SKELETON, its jumps standing. The memory,
    kept in the bank under ids minted here: what the rate has carried,
    the instant of the last capture, the rate then, and one branch per
    jump. Between two captures the part stands at

        position + carried + (time - since) * (rate_then + rate_now) / 2

    which is exact while the rate is straight in what glides: signals
    move their inputs on straight lines, so such a rate is straight in
    time, and what it carries is the trapezoid.
    """

    def __init__(self, record, target, sources, prefix, position,
                 unreadable):
        self.record = record
        self.target = target
        self.sources = sources
        self.described = record.described()
        #: The class whose body states the relation.
        self.stated_by = None
        self.carried_id = f'{prefix}_carried'
        self.since_id = f'{prefix}_since'
        self.rate_id = f'{prefix}_rate'
        self.prefix = prefix
        #: The position the relation states, as an expression over its
        #: sources, or None; and why it is not one, where it is not.
        self.position = position
        self.unreadable = unreadable
        self.branch_ids = ()
        self.jumps = ()
        self.written = ()
        self.skeleton = None
        self.reads = frozenset()
        self.switches = frozenset()
        self.carried = None
        self.closed = None
        self.closed_value = None

    def __repr__(self):
        return f'<motor {self.described}>'

    @property
    def memory(self):
        return (self.carried_id, self.since_id, self.rate_id) \
            + self.branch_ids

    def readable(self, refuse):
        """Refuse, through an event's `refuse`, a part whose position an
        event cannot be located on: a position law that is not an
        expression, or a rate curved in one of its inputs."""
        if self.unreadable is not None:
            refuse(f"it reads '{self.target}', which {self.described} "
                   f'moves, and {self.unreadable}')
        skeleton = as_node(self.skeleton)
        for name in sorted(self.reads):
            if _shape_of(_standing_except(skeleton, name)) is None:
                refuse(f"it reads '{self.target}', which {self.described} "
                       f'moves at the rate {_text(skeleton)}, and that rate '
                       f"curves as '{name}' moves: "
                       f'{_curving(skeleton, name)}. An event is SOLVED and '
                       f'never searched, so where it reads a motor\'s part '
                       f'the rate must be straight in every input it reads.')


def _compiled_motors(root, drivers, states, taken):
    """Every motor of `root`'s tree, compiled, in tree order, with every
    refusal the tree can state."""
    from machinome.node.assembly import _rest_children

    from .solving import _qualified

    records = []

    def visit(node):
        if getattr(node, '_states', None) is None:
            return
        records.extend((node, record)
                       for record in node.__dict__.get('_relations', ())
                       if record.relation.rate is not None)
        for child in _rest_children(node):
            visit(child)

    visit(root)
    if not records:
        return ()
    prefix = _memory_prefix(taken)
    motors = []
    for index, (stating, record) in enumerate(records):
        def refuse(detail, record=record):
            raise MachineError(f'{record.described()}: {detail}')

        target, qualified = _qualified(root, record.driven_ends[0])
        if not qualified:
            refuse(f'the part it moves, {target}, has no qualified id in '
                   f'this tree, so the memory of its rate cannot be kept.')
        sources = []
        for end in record.rate_ends:
            identifier, _qualified_id = _qualified(root, end)
            if (identifier not in drivers and identifier not in states
                    and identifier != target):
                refuse(f"its rate reads '{identifier}', which is neither a "
                       f'declared input, a declared state nor the part it '
                       f'moves. A rate reads what the machine banks, and '
                       f'the part it moves; a part another relation moves '
                       f'is read through the inputs that move it.')
            sources.append(identifier)
        position = None
        unreadable = None
        law = record.law.position
        if law is not None:
            pose = [symbol(identifier) for identifier in sources
                    if identifier != target]
            try:
                returned = law.forward(*pose)
            except Exception as failure:
                returned = None
                unreadable = (f'its position law {law!r} cannot be applied '
                              f'to symbols ({type(failure).__name__}: '
                              f'{failure})')
            if returned is not None:
                if isinstance(returned, (int, float)) \
                        and not isinstance(returned, bool):
                    position = _num(returned)
                elif symbolic(returned) is None:
                    unreadable = (f'its position law returned '
                                  f'{returned!r}, which is not an '
                                  f'expression over its sources')
                else:
                    position = as_node(returned)
        motor = _Motor(record, target, tuple(sources),
                       f'{prefix}{index}', position, unreadable)
        motor.stated_by = type(stating).__name__
        _compile_rate(motor, refuse)
        motors.append(motor)
    return tuple(motors)


def _compile_rate(motor, refuse):
    """The rate law of `motor`, applied once to a symbol per source:
    its skeleton, its branches and what it reads."""
    try:
        returned = motor.record.rate_law(
            *[symbol(identifier) for identifier in motor.sources])
    except Exception as failure:
        refuse(f'its rate law {motor.record.rate_law!r} cannot be applied '
               f'to symbols ({type(failure).__name__}: {failure}). A rate '
               f'law is an expression over its sources: write it with '
               f'machinome.math, whose primitives are symbolic.')
    if isinstance(returned, bool):
        refuse(f'its rate law returned {returned!r}, which is neither a '
               f'number nor an expression.')
    if isinstance(returned, (int, float)):
        returned = _num(returned)
    root, jumps = checked_expression(returned, refuse, 'a rate law')
    for jump in jumps:
        if jump.op == '%':
            refuse(f'its rate law takes a remainder, '
                   f'{_text(jump)}, which is not a switch: a rate switches '
                   f'at a floor, a ceil, a sign or a comparison.')
        inside = set(postorder([jump])) - {jump}
        if any(other in inside for other in jumps):
            refuse(f'its rate law switches inside a switch, at '
                   f'{_text(jump)}: state one switch over the other\'s '
                   f'inputs.')
    motor.branch_ids = tuple(f'{motor.prefix}_b{k}'
                             for k in range(len(jumps)))
    skeleton = _replaced_nodes(root, {
        jump: _free(name) for jump, name in zip(jumps, motor.branch_ids)})
    reads = free_names(skeleton) - set(motor.branch_ids)
    if motor.target in reads:
        refuse(f"its rate reads the part it moves, '{motor.target}', "
               f'outside a switch: {_text(skeleton)}. A part whose rate '
               f'grows with where it stands has no closed form between two '
               f'captures; a rate reads its own part only to switch, at a '
               f'comparison, a floor, a ceil or a sign.')
    motor.skeleton = GraphValue(skeleton)
    motor.reads = frozenset(reads)
    motor.written = tuple((jump.op, _argument_graph(jump, {}), _text(jump))
                          for jump in jumps)
    motor.switches = frozenset().union(
        *(free_names(argument) for _op, argument, _ in motor.written)) \
        - {motor.target}
    carried = _binop('+', _free(motor.carried_id), _binop('/', _binop(
        '*', _binop('-', _free(CLOCK_NAME), _free(motor.since_id)),
        _binop('+', _free(motor.rate_id), skeleton)), _num(2.0)))
    motor.carried = GraphValue(carried)
    motor.closed = (carried if motor.position is None
                    else _binop('+', motor.position, carried))
    motor.closed_value = GraphValue(motor.closed)
    # Each switch over where the part stands, which it may read.
    motor.jumps = tuple(
        _Jump(primitive, '$j0', GraphValue(_substituted(
            as_node(argument), {motor.target: motor.closed})), 'affine')
        for primitive, argument, _written in motor.written)


def _captured(motors, before, after, instant):
    """The memory of `motors` captured at `instant`: what each rate has
    carried, read from the bank `before`; its branches and its rate,
    read from the bank `after`."""
    written = {}
    for motor in motors:
        written[motor.carried_id] = motor.carried.evaluate(before)
        written[motor.since_id] = instant
    values = dict(after)
    values.update(written)
    for motor in motors:
        for name, jump in zip(motor.branch_ids, motor.jumps):
            branch = _branch_of(jump, jump.argument.evaluate(values))
            values[name] = branch
            written[name] = branch
    for motor in motors:
        written[motor.rate_id] = motor.skeleton.evaluate(values)
    return written


class _Capture(Committing):
    """The simulation's own relation on one switch of a motor's rate law:
    located as an event is, firing where the switch changes branch
    EITHER way, writing nothing. Where it fires the motor is captured;
    it is not an event and is not reported."""

    either = True

    def __init__(self, motor, index, primitive, level, read_ids, jumps):
        self.motor = motor
        self.index = index
        self.record = None
        self.source_ids = ()
        self.target_ids = ()
        self.targets = ()
        self.primitive = primitive
        self.level = level
        self.jumps = jumps
        self.at = None
        self.law = None
        self.law_graphs = ()
        self.written = motor.written[index][2]
        self.shown = motor.written[index][1]
        self.described = (f'{motor.described}, its rate switching at '
                          f'{self.written}')
        self.joints = {}
        self.coordinate = motor.target
        self.read_ids = read_ids
        self.parts = {}
        self.placed = {}
        self.rated = frozenset()
        self.stated_by = None

    def __repr__(self):
        return f'<capture {self.described}>'

    def commit(self, bank, input_id, landing):
        return {}


def _captures_of(motors, drivers):
    """Every switch of every motor's rate law, as the simulation's own
    relation a run locates it by."""
    found = []
    for motor in motors:
        for index, jump in enumerate(motor.jumps):
            level = as_node(jump.argument)
            read_ids = tuple(sorted(free_names(level)))
            jumps = {}
            for identifier in read_ids:
                if identifier not in drivers and identifier != CLOCK_NAME:
                    continue
                shape = _shape_of(_standing_except(level, identifier))
                if shape is None:
                    raise MachineError(
                        f'{motor.described}: its rate switches at '
                        f'{motor.written[index][2]}, '
                        f"which curves as '{identifier}' moves: "
                        f'{_curving(level, identifier)}. A switch is SOLVED '
                        f'and never searched, so it must be straight in '
                        f'what moves.')
                jumps[identifier] = _Jump(jump.primitive, '$j0',
                                          GraphValue(level), shape)
            if not jumps:
                # A switch over states alone changes only at an event,
                # where the motor is captured anyway.
                continue
            capture = _Capture(motor, index, jump.primitive, level, read_ids,
                               jumps)
            argument = motor.written[index][1]
            _level, capture.rated = _rated(
                argument, {motor.target: motor}
                if motor.target in free_names(argument) else {}, drivers)
            found.append(capture)
    return tuple(found)


def _chattering(capture, asked):
    """A rate that switches again as soon as it has switched -- what a
    part driven against a stop that retreats more slowly than it
    advances does, meeting the stop again at every representable
    instant."""
    return TooManyEvents(
        f'{asked}: the rate of {capture.motor.described} would switch '
        f'at {capture.written} more than {_MAX_CROSSINGS} times in a row '
        f'with no time passing between them, so the machine never '
        f'settles. A part driven against a stop that retreats more slowly '
        f'than it advances switches so, meeting the stop again at every '
        f'representable instant, and such a part is not carried: let the '
        f'stop retreat at least as fast as the part advances, or switch '
        f'the motor off first. The run committed nothing: the bank and the '
        f'tree stand as they were.')


##############################################
# Plays: a follower held where its source last changed course

#: The prefix the ids of the memory a play keeps are minted under.
_HELD = '_play'

#: The free name a play's formula reads its source under, before the
#: source's own chain is put in its place.
_SOURCE = '$source'


class _HeldBinder:
    """What binds a play's follower while the engine poses the tree: the
    engine itself, from the play's source and its memory, before any
    `simulate()` runs, so a rest-default guard finds the follower bound
    and the play's relation is solved by the engine rather than by the
    enumeration. It HOLDS what it binds (`ports.held`): nothing else
    binds the follower while it does."""

    holds = True

    def described(self):
        return "the simulation's memory of where a Play holds its follower"

    def __repr__(self):
        return '<the memory of a Play>'


_HELD_BINDER = _HeldBinder()


class _Play:
    """One `Play(low, high)` relation, compiled against one tree.

    Between two captures a signal moves the chain's input one way, and
    so moves every follower of the chain one way, and the follower
    stands at

        max(source - high, min(held, source - low))

    `held` being where it stood at the last capture: memory the
    simulation keeps in the bank under an id it minted."""

    def __init__(self, record, source, follower, part, held_id):
        self.record = record
        self.described = record.described()
        #: The class whose body states the relation.
        self.stated_by = None
        self.source = source
        self.follower = follower
        self.part = part
        self.held_id = held_id
        self.low = record.law.low
        self.high = record.law.high
        #: The formula over the free name `_SOURCE` and the memory.
        self.shape = as_node(_play_max(
            symbol(_SOURCE) - self.high,
            _play_min(symbol(held_id), symbol(_SOURCE) - self.low)))
        #: The input the chain starts from, and the play the source is
        #: the follower of, if any: set once the chain is ordered.
        self.origin = None
        self.after = None
        #: The follower over the bank: the formula, its source composed
        #: down the chain to the input, as a graph and as a value.
        self.value_node = None
        self.value = None

    def __repr__(self):
        return f'<play {self.described}>'


def _play_max(left, right):
    from machinome.math import max as maximum

    return maximum(left, right)


def _play_min(left, right):
    from machinome.math import min as minimum

    return minimum(left, right)


def _compiled_plays(root, drivers, taken):
    """Every play of `root`'s tree, compiled and ordered along its chain
    from the input, with every refusal the tree can state: a source that
    is neither a declared input nor the follower of another play, a
    chain reaching a follower from itself, one source of two plays, a
    follower another relation drives too, and a follower the rest render
    left unbound."""
    from machinome.node.assembly import _rest_children
    from machinome.node.qualified import DriverIdError

    from .solving import _qualified

    records = []
    others = []
    stating = {}

    def visit(node):
        if getattr(node, '_states', None) is None:
            return
        for record in node.__dict__.get('_relations', ()):
            if getattr(record.law, '_machinome_play', False):
                records.append(record)
                stating[id(record)] = node
            else:
                others.append(record)
        for child in _rest_children(node):
            visit(child)

    visit(root)
    if not records:
        return ()
    prefix = _memory_prefix(taken, _HELD)
    plays = []
    for index, record in enumerate(records):
        def refuse(detail, record=record):
            raise MachineError(f'{record.described()}: {detail}')

        follower, qualified = _qualified(root, record.driven_ends[0])
        if not qualified:
            refuse(f'its follower, {follower}, has no qualified id in this '
                   f'tree, so where it is held cannot be kept.')
        source, _qualified_id = _qualified(root, record.driver_ends[0])
        node = record.driven_ends[0].node
        try:
            part = '.'.join(instance_path(node, root))
        except DriverIdError:
            part = ''
        play = _Play(record, source, follower,
                     part or type(root).__name__, f'{prefix}{index}_held')
        play.stated_by = type(stating[id(record)]).__name__
        slot = record.driven_ends[0].slot
        for other in others + records:
            if other is record:
                continue
            if any(end.slot is slot for end in other.driven_ends):
                refuse(f"its follower '{follower}' is driven by "
                       f'{other.described()} too. A play is the one writer '
                       f'of its follower: the follower stands where the '
                       f'play holds it, and nothing else may move it.')
        plays.append(play)
    by_follower = {play.follower: play for play in plays}
    sources = {}
    for play in plays:
        sources.setdefault(play.source, []).append(play)
    for source, outgoing in sources.items():
        if len(outgoing) > 1:
            listed = ', '.join(play.described for play in outgoing)
            raise MachineError(
                f"'{source}' is the source of two plays, {listed}. A chain "
                f'of plays is one line from an input: each coordinate is '
                f'the source of at most one play, and a part that several '
                f'wheels follow is followed through the chain.')
    for play in plays:
        seen = [play]
        current = play
        while current.source not in drivers:
            before = by_follower.get(current.source)
            if before is None:
                raise MachineError(
                    f"{current.described}: its source '{current.source}' "
                    f'is neither a declared input nor the follower of '
                    f'another play. A play holds its follower where its '
                    f'source last changed course, so its source moves one '
                    f'way while a signal carries it: an input, or the '
                    f'follower of a play an input carries. A part an '
                    f'ordinary relation, a wiring or a formula moves can '
                    f'turn back along one signal.')
            if before in seen:
                raise MachineError(
                    f"{play.described}: its chain of plays reaches "
                    f"'{before.follower}' from itself, so no input carries "
                    f'it. A chain of plays starts at a declared input.')
            seen.append(before)
            current = before
        play.origin = current.source
        play.after = by_follower.get(play.source)
    ordered = []

    def place(play):
        if play in ordered:
            return
        if play.after is not None:
            place(play.after)
        source = (_free(play.source) if play.after is None
                  else play.after.value_node)
        play.value_node = _substituted(play.shape, {_SOURCE: source})
        play.value = GraphValue(play.value_node)
        ordered.append(play)

    for play in plays:
        place(play)
    return tuple(ordered)


def _rest_held(plays):
    """`{held id: value}`: where each play's follower stands as the rest
    render left it, refused by name where it left none."""
    found = {}
    for play in plays:
        value = getattr(play.record.driven_ends[0].slot, '_value', None)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise MachineError(
                f"{play.described}: its follower '{play.follower}' has no "
                f'value where the machine is built. A play holds its '
                f'follower where it stands, so the follower needs a value '
                f'to start from: bind it in simulate() under a guard that '
                f'finds it unbound.')
        found[play.held_id] = float(value)
    return found


def _admitted(plays, bank):
    """Refuse a bank in which a play's follower stands outside the
    interval its source admits: a play never moves its follower to where
    it could not have been carried."""
    for play in plays:
        source = (bank[play.source] if play.after is None
                  else play.after.value.evaluate(bank))
        held = bank[play.held_id]
        lower, upper = source - play.high, source - play.low
        if not lower <= held <= upper:
            raise MachineError(
                f"{play.described}: its source '{play.source}' stands at "
                f"{source!r} and its follower '{play.follower}' at "
                f'{held!r}, outside the interval [{lower!r}, {upper!r}] '
                f'the play admits there. A play never moves its follower '
                f'to where it could not have been carried: start the '
                f'follower inside it, or the source.')


def release_followers(root):
    """Unbind every play follower a previous simulation over `root`
    posed itself, so the rest render that follows poses the tree as no
    simulation had touched it."""
    for slot in root.__dict__.pop('_held_slots', ()):
        if isinstance(getattr(slot, 'binder', None), _HeldBinder):
            slot._value = None
            slot.binder = None
            slot._enum_marker = None


##############################################
# Controls, compiled from the chains of the coordinates they move

class _Reached:
    """What compiling a control asks of the machine about the
    coordinates it may move: each one's declared unit and domain
    (`declared`), and the inputs whose chain reaches it (`sources`,
    keyed through `keys`). A coordinate's chain is composed the first
    time a control asks for it, and kept."""

    def __init__(self, chains, coordinates, drivers):
        from .solving import _declared_coordinates

        self.chains = chains
        self.drivers = frozenset(drivers)
        self.declared = _declared_coordinates(coordinates)
        self.keys = {identifier: identifier for identifier in coordinates}
        self.sources = self
        self._graphs = {}

    def chain(self, coordinate):
        """`coordinate`'s chain over the bank, refused by name where the
        bank cannot reach it."""
        found = self._graphs.get(coordinate)
        if found is None:
            from .solving import ControlError

            def refuse(detail):
                raise ControlError(
                    f"a control moves the coordinate '{coordinate}', and "
                    f'{detail}')

            found = self.chains.of(coordinate, refuse,
                                   f"the coordinate '{coordinate}'")
            self._graphs[coordinate] = found
        return found

    def get(self, coordinate, default=frozenset()):
        """The declared inputs among the free names of `coordinate`'s
        chain: the inputs that can move it."""
        return frozenset(free_names(self.chain(coordinate))) & self.drivers


def _compiled_machine_controls(root, drivers, states, plays, controls,
                               instructions):
    """Every declared control of `root`'s tree, compiled in qualified
    name order, with what reaches each coordinate read off its chain,
    and the chains it reads."""
    from .solving import _compiled_controls, qualified_coordinates

    coordinates = qualified_coordinates(root)
    bank = set(drivers) | set(states) | {play.held_id for play in plays}
    reached = _Reached(_Chains(root, bank, coordinates, plays), coordinates,
                       drivers)
    return _compiled_controls(root, reached, coordinates, controls,
                              instructions), reached


def _per_unit(reached, drivers, rest, control):
    """The coordinate units `control`'s part moves per design unit its
    input travels: the coordinate's chain evaluated at the rest bank and
    at the rest bank with the input displaced by the seed a running
    program measures with, in both directions. The forward reading is
    published; both zero, or two that disagree beyond the window a
    curved law keeps within, are refused, as a running program refuses
    them."""
    from .solving import (_CONTROL_AGREEMENT, ControlError,
                          _control_displacement)

    chain = GraphValue(reached.chain(control.coordinate))
    native, design = _control_displacement(drivers[control.input])
    standing = chain.evaluate(rest)

    def moved(displacement):
        values = dict(rest)
        values[control.input] = rest[control.input] + displacement
        return chain.evaluate(values) - standing

    forward = moved(native) / design
    backward = moved(-native) / -design
    if forward == 0.0 and backward == 0.0:
        raise ControlError(
            f"the control '{control.name}' moves "
            f"{'.'.join(control.part)} with the input "
            f"'{control.input}', and at the rest bank that part does "
            f"not move with that input at all: displacing "
            f"'{control.input}' moves the coordinate "
            f"'{control.coordinate}' by nothing in either direction. "
            f"Reaching a coordinate through its chain is necessary and not "
            f"sufficient -- an input coupled only through a law that is "
            f"disengaged at rest reaches it and moves it not at all -- so "
            f"there is no scale for the gesture.")
    window = _CONTROL_AGREEMENT * max(abs(forward), abs(backward))
    if abs(forward - backward) > window:
        raise ControlError(
            f"the control '{control.name}' moves the coordinate "
            f"'{control.coordinate}' with the input '{control.input}', "
            f"and the two directions do not agree at the rest bank: "
            f"forward reads {forward!r} and backward {backward!r} "
            f"coordinate units per design unit. A law whose response "
            f"at rest is not one number gives the gesture no single "
            f"scale, and a drag scaled by one of them would be wrong "
            f"in the other direction. A law that merely CURVES agrees "
            f"well inside the window of "
            f"{_CONTROL_AGREEMENT!r} relative; this is a kink, a jump "
            f"or a one-way law at the value the part rests at.")
    return forward


##############################################
# What a part's position reads

def _position_reads(root, machine):
    """`{input: part}` for every name a published pose expression of
    `root`'s tree reads -- a part's placement, a flexible part's shape or
    the turns of a figure's bones -- with the path of the first part, in a
    depth-first walk, that reads it, a figure for its bones. Read off the
    tree as the build path publishes it, symbolically,
    so a name reached through a binding is reached too, a play's follower
    where the play holds it. A colour a state chooses is not a position,
    and is not read; nor is what a rate has carried, its `travel`: an
    input read only by a rate law changes the part's speed and not where
    it stands.

    Each node of the published graph is visited once, however many
    expressions share it: a name below a node already visited was found
    there, for the same part or for one before it, and the first part is
    the one a name is given."""
    from machinome.core.serializer import serialize_node, symbolic_document

    with symbolic_document(root, machine, travel=False):
        tree = serialize_node(root, lambda node: None, graph_values=True)
    found = {}
    seen = set()

    def walk(entry, path):
        names = set()
        for operation in entry.get('operations', ()):
            _names_in(operation, names, seen)
        if 'flexible' in entry:
            _names_in(entry['flexible'].get('params', {}), names, seen)
        for bone in entry.get('bones', ()):
            _names_in(bone.get('turns', ()), names, seen)
        for name in sorted(names):
            found.setdefault(name, '.'.join(path) or type(root).__name__)
        for child in entry.get('children', ()):
            walk(child, path + (child['name'],))

    walk(tree, ())
    return found


def _names_in(value, found, seen):
    """Add to `found` the free names of every expression inside `value`,
    a published value made of numbers, expressions, lists and mappings,
    that are not below a node of `seen`, and to `seen` every node
    visited."""
    node = symbolic(value)
    if node is not None:
        before = len(seen)
        found.update(item.text for item in postorder([node], seen)
                     if item.kind == 'name')
        if _COUNTS is not None:
            _count('position_nodes', len(seen) - before)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _names_in(item, found, seen)
    elif isinstance(value, dict):
        for item in value.values():
            _names_in(item, found, seen)


##############################################
# The arithmetic of a run's path

class _Piece:
    """One straight piece of a run's path: the point it starts at and the
    one it ends at, every input with a signal on its way and the clock by
    name; the inputs whose signals are on their way along it, and those
    that stop moving where it ends; the stops met there, and the inputs
    they halt, each where it is halted."""

    __slots__ = ('first', 'last', 'moving', 'ending', 'stops', 'halted')

    def __init__(self, first, last, moving):
        self.first = first
        self.last = last
        self.moving = moving
        self.ending = set()
        self.stops = []
        self.halted = {}

    def halt(self, reached, motions):
        """Write down the stops `reached` (`Machine._clip_piece`), which
        halt the machine where this piece ends, and take the inputs they
        halt out of `motions`."""
        landed, met, names = reached
        for level, read, held in met:
            bounded = level.bounded
            self.stops.append(Stop(
                bounded.coordinate, bounded.side,
                bounded.bound.evaluate(held), bounded.chain.evaluate(held),
                landed[CLOCK_NAME],
                {input_id: landed[input_id] for input_id in read}))
        for input_id in names:
            motions.pop(input_id, None)
            self.halted[input_id] = landed[input_id]


def _reached(path, at, cut):
    """The point the machine comes to on the piece `at` of `path`: its end,
    or `cut` where that is on it (`Machine._first_met`)."""
    if cut is not None and cut[0] == at:
        return cut[1][0]
    return path[at].last


def _arrived(motions, instant):
    """Take out of `motions` every signal that has arrived by
    `instant`."""
    for input_id, signal in list(motions.items()):
        if signal.ends <= instant:
            del motions[input_id]


def _derived(point, end, name, landing):
    """The whole path point at which the moving `name` stands at
    `landing`, on the straight piece from `point` to `end`: the landed
    name exactly, every other name -- the clock included -- at the same
    fraction of the piece, and the piece's end itself where the landing
    is its end."""
    if landing == end[name]:
        return dict(end)
    fraction = (landing - point[name]) / (end[name] - point[name])
    if fraction == 1.0:
        # Short of the end by less than the fraction can say: no other
        # name is carried past its own end, the clock least of all.
        return {**end, name: landing}
    return {other: (landing if other == name else
                    point[other] + (end[other] - point[other]) * fraction)
            for other in end}


def _at_instant(first, end, instant):
    """The whole path point at clock `instant` on the straight piece
    from `first` to `end`: every name at the fraction of the piece the
    instant is, and the piece's end itself at its end instant."""
    if instant == end[CLOCK_NAME]:
        return dict(end)
    start = first[CLOCK_NAME]
    fraction = (instant - start) / (end[CLOCK_NAME] - start)
    return {name: (instant if name == CLOCK_NAME else
                   first[name] + (end[name] - first[name]) * fraction)
            for name in end}


def _onward(found, point, end):
    """`found`, a path point put at a fraction of its whole piece, with
    no name outside the way the run still has on it, from `point` to
    `end`. The fraction rounds: a name an event landed exactly would
    otherwise stand behind that landing at the next event, and cross the
    same surface again."""
    return {name: min(max(value, min(point[name], end[name])),
                      max(point[name], end[name]))
            for name, value in found.items()}


def _halted(landed, first, found, end):
    """Where every name stands on a piece to `end` halted at `landed`, the
    point of the earliest of the stops `found` on it, landed in `first`.

    The fraction of the piece that stop is puts every other name where it
    is by a rounding, and the piece is halted at one instant. Where the
    clock stands at the piece's end no time is left for another name to
    go on, so each stands at its own end, or where the earliest stop landed
    in the clock puts it; and no input stands past the landing of a stop
    found for it."""
    landed = dict(landed)
    if first != CLOCK_NAME and landed[CLOCK_NAME] == end[CLOCK_NAME]:
        timed = [own for _fraction, name, _along, own, _stop in found
                 if name == CLOCK_NAME]
        others = min(timed, key=lambda own: own[CLOCK_NAME], default=end)
        landed = {**others, first: landed[first]}
    for _fraction, name, _along, own, _stop in found:
        if name != CLOCK_NAME:
            nearer = min if end[name] > own[name] else max
            landed[name] = nearer(landed[name], own[name])
    return landed


def _exceeded(together, at):
    """The entries of `together`, `(level, names, values)`, whose level
    is above its limit with its `names` where the path point `at` puts
    them: each with the values it reads there."""
    exceeded = []
    for level, names, values in together:
        if _COUNTS is not None:
            _count('bound_evaluations')
        held = dict(values)
        for name in names:
            held[name] = at[name]
        if level.bounded.level.evaluate(held) > level.threshold:
            exceeded.append((level, names, held))
    return exceeded


def _drawn_back(together, point, landed, met):
    """`landed`, where a piece from `point` is halted with a level of
    `together` above its limit, drawn back to the last instant at which
    none is; and the stops met there.

    `met` are the stops met at `landed`. An input landed in itself is at
    its own bound, and stands there while the others are drawn back,
    where every level that reads it is straight in the inputs that move it
    and is inside its limit with it there: such a level comes inside
    within the rounding that put it out. Otherwise every name is drawn
    back along the piece, and what is met is the levels that the next
    instant would exceed."""
    start, end = point[CLOCK_NAME], landed[CLOCK_NAME]
    stood = {name: landed[name] for _level, names, _held in met
             if len(names) == 1 for name in names}

    def at(instant):
        if instant <= start:
            return {**point, **stood}
        if instant >= end:
            return landed
        return {**_at_instant(point, landed, instant), **stood}

    if any(not stood.keys().isdisjoint(names)
           and not level.bounded.straight(names)
           for level, names, _values in together) or _exceeded(
               together, at(start)):
        stood = {}

    def inside(instant):
        # Where the piece starts nothing is admitted.
        return float(instant <= start
                     or not _exceeded(together, at(instant)))

    instant = far_side_of(
        inside, 0.0, end, -1.0,
        lambda: _unstopped(together[0][0].bounded, CLOCK_NAME),
        scale=max(abs(start), abs(end)))
    drawn = at(instant)
    if stood:
        return drawn, [stop for stop in met
                       if len(stop[1]) == 1 and stop[1][0] in stood]
    return drawn, [
        (level, names, {**values, **{name: drawn[name] for name in names}})
        for level, names, values in _exceeded(
            together, at(math.nextafter(instant, math.inf)))]


def _sooner(name, landing, landed, earliest, point, end):
    """Whether an event landed in `name` at `landing` comes before the
    `earliest` found so far on the piece from `point` to `end`: compared
    in the name where both landed in one, so no rounding of the instant
    can reorder them, and by instant otherwise."""
    other, other_landing, other_landed = earliest
    if name == other:
        direction = math.copysign(1.0, end[name] - point[name])
        return direction * (landing - other_landing) < 0.0
    return landed[CLOCK_NAME] < other_landed[CLOCK_NAME]


##############################################
# What a producer takes from a root with a `State`


def machine_of(root):
    """The compiled machine of a root with a `State` and its REST BANK,
    taken WITHOUT taking the tree over.

    The machine is COMPILED by constructing the simulation, so the
    published machine is the simulation's by construction rather than by
    two implementations agreeing, and every refusal `compile_machine` and
    `compile_bounds` make is made before a document exists. Every node's
    snapshot is put back and the tree re-rendered afterwards, so a
    caller that held a posed tree still holds one -- which is what the
    browser-snapshot capture needs, that producer arriving with the tree
    posed at `--drive` values. A simulation owns no tree, so nothing is
    released.

    A root the simulation cannot be constructed over has no machine to
    publish, and this raises exactly what `Sim` raises.
    """
    from .solving import _restore, _snapshots
    from .sim import Sim

    snapshots = _snapshots(root)
    try:
        sim = Sim(root)
        return sim._machine, dict(sim.initial.values)
    finally:
        _restore(snapshots, root)
