# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The compiled program: a running root's relations as EXPRESSIONS over
coordinate ids.

Untimed and looping, a relation sets its driven coordinate to
``f(driver)``. Running, it contributes ``f(end) - f(start)`` over a tick,
from where the coordinate stood -- which is exact across the kinks of
``abs``, ``min`` and ``max`` and of the compositions built on them,
because it is the difference of two exact evaluations. Nothing about the
law changes; what changes is which of its two readings the run takes.

To take the difference of two evaluations the run has to be able to
EVALUATE the law at values of its own choosing, and a law is already an
expression builder: ``Affine.forward`` is ordinary arithmetic over
whatever it is handed, ``machinome.math``'s primitives emit ``call``
nodes whose names are the closed list ``SYMBOLIC_BUILTINS``, and a
``symbol()`` builds the graph. So each law is applied ONCE here, to a
symbolic token per source coordinate, in the direction the REST RENDER
solved it, and the graph that application builds -- over the qualified
ids of its sources -- is what the run evaluates on every tick.

A DISCONTINUOUS primitive (``floor``, ``ceil``, ``sign``, ``%``, a
comparison) is a JUMP, and a graph carrying one is compiled a second
time, into a ``JumpPlan``: the jump nodes in the graph's postorder, each
with the LEVEL QUANTITY whose surfaces it crosses, and a SKELETON of the
whole law with every jump node replaced by a branch placeholder. Over a
tick the plan cuts the path at every crossing it meets, reads one branch
per jump node at each piece's midpoint -- which makes the law continuous
there -- and sums the branch-substituted law's change over the pieces.
So a jump never moves a part, and nothing in the sum ever spans one.

That application is also the inspection. What the expression cannot say
is refused by relation identity, at construction, rather than integrated
wrongly: a law that raises when handed a symbol, or whose graph holds
text the framework cannot evaluate, is not an expression over its
sources at all; an edge into a bank coordinate whose source nothing in
the program computes is a value stated in ``simulate()`` rather than as
a relation; a law that can move its coordinate only by JUMPING states
arithmetic rather than a mechanism; and a jumping law driving no
coordinate the run owns has nowhere to keep the history a subtracted
jump implies.

This module is imported by ``Sim.__init__`` only when the root declares
``Time.running()``, so a model that declares no running time pays for
none of it (capability ``cli-startup-cost``).
"""

import hashlib
import math
import struct
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace

from machinome.expression_graph import (ExpressionNode, GraphValue, as_node,
                                        free_names, postorder, symbol,
                                        symbolic)
from machinome.motion.couplings import ClockRef
from machinome.motion.ports import CLOCK_NAME
from machinome.node.qualified import driver_id, instance_path

# What the engine solves and compiles with, which this module uses too.
from .solving import (ControlError, JumpPlan, LandingInvariantError,
                      TooManyCrossings, UnsupportedLaw, _AFFINE,
                      _BISECTION_ROUNDS, _COMPARISONS, _CONTROL_AGREEMENT,
                      _CONTROL_DISPLACEMENT, _CROSSING_TOLERANCE, _Control,
                      _JUMP_CALLS, _JUMP_OPERATORS, _Jump, _KINK_CALLS,
                      _KinkCuts, _LevelPaths, _MAX_CROSSINGS, _MOVABLE,
                      _PATH_OPERATORS, _PathValue, _Rewritten, _SUBDIVISIONS,
                      _StandingBindSnapshot, _THE_RUN, _WALK_STRIDES, _along,
                      _argument_graph, _branch_of, _checked_bound_graph,
                      _checked_input, _checked_instruction, _chosen,
                      _compiled_bound, _compiled_controls,
                      _compiled_reading_bound, _compiled_spans,
                      _contributed_span, _control_displacement,
                      _declared_coordinates, _deduplicated, _degree_of,
                      _from_ordinal, _held_moving_path_value,
                      _held_path_node_value, _is_jump, _joined, _kink_level,
                      _law_call, _leveled, _merged, _moving_names,
                      _moving_path_value, _no_level, _on_surface, _ordinal,
                      _path_input_bits, _path_node_value, _placed_geometry,
                      _placeholder_prefix, _plan_of, _posing_joint,
                      _published_plan, _published_span, _qualified,
                      _qualified_reads, _refuse_a_jump_in_a_side, _renamed,
                      _restore, _selected_joint, _shape_of, _skeleton,
                      _snapshots, _standing_input_bits, _surfaces, _too_many,
                      _units, _unlanded, _visited, checked_expression,
                      far_side_of, qualified_coordinates)


class MembershipInvariantError(RuntimeError):
    """The two readings of one tree disagreed about what a block holds.

    An INTERNAL invariant of the compile, not a model's mistake: the
    construction pre-pass decides which relations bind nothing at rest
    and the compile decides which are ordered per piece, and they agree
    by construction -- the pre-pass keeps only a cycle holding a banked
    driven end, and a block whose gives hold an intermediate is refused
    before this is reached. It is raised where a landing invariant is
    raised, and for the same reason: an impossible reading is reported
    rather than rendered. It happens at CONSTRUCTION, where there is no
    tick to commit or refuse, which is why it is its own kind.
    """


@dataclass(frozen=True)
class Crossing:
    """One jump surface met inside one tick.

    `level` is the surface value in the LEVEL QUANTITY's own units -- the
    integer for `floor`, `ceil` and `%`, zero for `sign` and a
    comparison -- and `t` is the fraction of the tick at which it was
    reached. `relation` and `coordinate` are computed once at compile
    time, so appending an entry costs a tuple and no formatting.
    """

    tick: int
    relation: str
    coordinate: str
    primitive: str
    level: float
    t: float


@dataclass(frozen=True)
class Constraint:
    """One bound that READS other coordinates, compiled.

    `graph` is the bound's expression over the bounded coordinate's own
    id and `reads`; `edges` is the SUB-PROGRAM -- the compiled edges
    determining the bounded coordinate and every read, in program order
    -- and `candidates` the inputs reaching any of them. The last two
    are projections of the program's own `edges` and `sources` with no
    decision in them, so a document publishes neither.
    """

    identifier: str
    side: str
    graph: object
    reads: tuple
    edges: tuple
    candidates: tuple


@dataclass(frozen=True)
class Stop:
    """One declared bound reached inside one tick.

    `bound` is `'low'` or `'high'` and `value` is that bound EVALUATED
    for this tick -- a number for a number bound, the last seated tooth
    for a ratchet. For a bound over the coordinate's own value alone it
    is also the value the coordinate now holds, exactly; for a bound
    that READS OTHER COORDINATES it is not, because there is nothing to
    snap to and the coordinate that stopped may not have moved at all.
    `t` is the fraction of the tick at which it was reached and
    `inputs` names the actual inputs the stop blocked, sorted.
    `time_drives` separately names blocked autonomous relation identities;
    it is empty for command-only stops.

    A stop is a BOUND OF A COORDINATE, which stops motion; a `Crossing`
    is a JUMP SURFACE of a law, which moves nothing. They answer
    different questions and live in different rings.
    """

    tick: int
    coordinate: str
    bound: str
    value: float
    t: float
    inputs: tuple
    time_drives: tuple = ()


def _dependence(plan, own):
    """Which of a plan's jump nodes DEPEND on the driven coordinate.

    A node depends on it when that coordinate is among the free names of
    the node's ARGUMENT SUBTREE in the original graph. Read off the plan,
    where every inner jump is already a placeholder, that is: the node's
    level quantity names the driven id, OR it names the placeholder of a
    node that depends on it -- the same set, because a placeholder stands
    for exactly the subtree it replaced.

    Dependence is therefore UPWARD CLOSED along the nesting, which is
    what makes the independent nodes a well formed plan of their own.
    """
    found = {}
    for jump in plan.jumps:
        names = free_names(as_node(jump.argument))
        found[jump.placeholder] = (own in names
                                   or any(found.get(name, False)
                                          for name in names))
    return found


def _chattering(described, coordinate, jump):
    return UnsupportedLaw(
        f'{described}: {coordinate} stands exactly on a surface of its '
        f'{jump.primitive} and each branch carries the level back across '
        f'it -- a sliding mode, not a mechanism. The framework integrates '
        f'a law piece by piece, and there is no piece here to integrate. '
        f'The tick committed nothing: the bank, the tick count and the '
        f'tree stand as they were.')


class _Retained:
    """How ONE driven end whose own law READS it is integrated.

    The split is decided HERE, once, at compile time: the plan's jump
    nodes that do NOT depend on the driven coordinate keep ADR-107's
    whole partition -- built by `_partition` itself, over a plan of
    exactly that subset -- and the ones that DO are WALKED inside each of
    its pieces, their branches read at the piece's LEFT END from the
    value the coordinate RETAINS there.

    A midpoint is no use to a dependent node: the coordinate's value
    there is a consequence of the branch being asked for. The retained
    value is the one value known without assuming the answer, and it is
    the mechanism's own reading -- a rack meets the tooth the wheel is
    standing on.
    """

    __slots__ = ('plan', 'own', 'dependent', 'outer', 'shape', 'kinks')

    def __init__(self, plan, own):
        dependence = _dependence(plan, own)
        self.plan = plan
        self.own = own
        self.dependent = tuple(jump for jump in plan.jumps
                               if dependence[jump.placeholder])
        self.outer = JumpPlan(plan.skeleton,
                              [jump for jump in plan.jumps
                               if not dependence[jump.placeholder]])
        # The SKELETON's shape along the path, which is what decides
        # whether the driven coordinate's OWN path is affine in `t` on a
        # piece -- and so whether a dependent level's crossing is SOLVED
        # or searched. A KINKED skeleton is affine between its own
        # breakpoints, so the piece is cut there first and `own_at` is
        # affine inside each sub-piece.
        self.shape = _shape_of(as_node(plan.skeleton))
        self.kinks = _KinkCuts(plan.skeleton) if self.shape == 'kinked' \
            else None

    def __repr__(self):
        return (f'<retained reading of {self.own}: '
                f'{len(self.dependent)} dependent, '
                f'{len(self.outer.jumps)} independent>')

    def increment(self, start, delta, described, coordinate,
                  crossings=None, tick=0, forced=None, law_edge=None):
        """`(increment, landing)`: what this end MOVES BY over the tick,
        and the ABSOLUTE value it holds at the tick's end where at least
        one cut placed it -- None where none did."""
        walk = _Walk(self, start, delta, described, coordinate, forced,
                     law_edge)
        increment, landing, _cuts = walk.run(crossings, tick)
        return increment, landing

    def cuts(self, start, delta, described, coordinate, forced=None,
             law_edge=None):
        """The breakpoints the two layers together put on the path, the
        SKELETON's own kinks included: between two of them the driven
        coordinate's value is affine in `t`, which is what lets a stop on
        it be solved piece by piece rather than searched."""
        walk = _Walk(self, start, delta, described, coordinate, forced,
                     law_edge)
        return walk.run(None, 0, cutting=True)[2]


class _Walk:
    """One driven end's piece-by-piece walk over one tick."""

    __slots__ = ('reading', 'plan', 'own', 'start', 'delta', 'described',
                 'coordinate', 'taken', 'forced', 'law_edge', '_skeleton_path',
                 '_skeleton_bound', '_level_paths', '_level_bound',
                 '_outer_paths', '_live_branches', '_closed_right')

    def __init__(self, reading, start, delta, described, coordinate,
                 forced=None, law_edge=None):
        self.reading = reading
        self.plan = reading.plan
        self.own = reading.own
        self.start = start
        self.delta = delta.copy()
        # The driven coordinate's own source moves by NOTHING along the
        # path: what it holds on a piece is what the pieces before it
        # produced, never an increment the tick handed it.
        self.delta[self.own] = 0.0
        if hasattr(self.delta, 'hold'):
            self.delta.hold(self.own)
        self.described = described
        self.coordinate = coordinate
        # A SELECTOR's level reads no coordinate the block determines --
        # the driven end included -- so a forced node is always an
        # INDEPENDENT one in `_Retained`'s split, and forcing reaches the
        # whole walk through layer one alone.
        self.forced = forced
        self.law_edge = law_edge
        self.taken = 0
        # Only what moves along this WALK's path is evaluated
        # (design.md section 3.3): the skeleton and each dependent jump's
        # level get ONE path value each, built here and re-bound per
        # piece on `branches`; the outer layer's own jump levels share
        # ONE `_LevelPaths` for the whole walk, re-bound per piece on
        # `inner`. None of this outlives the walk.
        moving = _moving_names(self.delta)
        self._skeleton_path = _PathValue(self.plan.skeleton, moving)
        self._skeleton_bound = None
        self._level_paths = {jump.placeholder:
                             _PathValue(jump.argument, moving | {self.own})
                             for jump in reading.dependent}
        self._level_bound = {}
        self._outer_paths = _LevelPaths(moving)
        # `_skeleton`/`_level` key a piece by `id(branches)`. That is
        # only safe as long as no two DIFFERENT `branches` dicts built
        # during this walk can ever share an address -- which CPython
        # would happily do the moment an earlier one is garbage
        # collected (`_tentative`'s own docstring; the bug this walk was
        # fixed for, evidence.md task 6.1). Keeping every `branches`
        # dict this walk ever builds alive here, for the walk's whole
        # life, is what makes that safe.
        self._live_branches = []

    ##############################################
    # The two layers

    def run(self, crossings, tick, cutting=False, trajectory=None, closed=False):
        # A restricted source interval owns its right boundary when another
        # interval follows it inside the same request.
        self._closed_right = closed
        own0 = self.start[self.own]
        if not any(value for name, value in self.delta.items()
                   if name != self.own):
            # A tick in which no SOURCE moves contributes zero without
            # evaluating the law, exactly as any other law's does.
            return 0.0, None, (0.0, 1.0)
        outer = self._outer(crossings, tick)
        own_left = own0
        landed = False
        cuts = [0.0]
        for left, right in zip(outer, outer[1:]):
            outer_branches = self._outer_branches(left, right)
            t = left
            while True:
                branches = self._decide(t, right, own_left, outer_branches)
                base = self._skeleton(t, branches)

                def own_at(s, branches=branches, base=base,
                           own_left=own_left):
                    """The driven coordinate's own path on this piece --
                    one ordinary evaluation, because the substituted
                    skeleton does not name it.

                    The skeleton's CHANGE is taken first. Left to right,
                    `(own_left + S) - base` rounds whenever `|S|` is
                    comparable to `|own_left|`, so a piece whose skeleton
                    does not move would still shift the coordinate by an
                    ulp; taken this way an unchanged skeleton adds a true
                    zero and the coordinate keeps the exact float it
                    held."""
                    return own_left + (self._skeleton(s, branches) - base)

                cut = self._first_cut(t, right, own_left, branches, own_at)
                if trajectory is not None:
                    finish = right if cut is None else cut[0]
                    trajectory.append((t, finish, own_at, branches))
                if cutting and self.reading.kinks:
                    # The SKELETON's own kinks, inside the piece this
                    # branch reading holds over: between two of them the
                    # driven coordinate's value is affine in `t`. Asked
                    # only when the caller WANTS the cuts -- a stop being
                    # localized -- so an ordinary tick pays nothing for
                    # them.
                    cuts.extend(self._skeleton_cuts(
                        t, right if cut is None else cut[0], branches))
                if cut is None:
                    own_left = own_at(right)
                    break
                where, crossed = cut
                own_star = own_at(where)
                self.taken += 1
                if self.taken > _MAX_CROSSINGS:
                    raise _too_many(self.described, self.coordinate,
                                    crossed[0][1], self.taken)
                own_left = self._land(crossed, where, own_left, own_star,
                                      branches)
                landed = True
                if crossings is not None:
                    crossings.extend(
                        Crossing(tick, self.described, self.coordinate,
                                 jump.primitive, level, where)
                        for level, jump in crossed)
                cuts.append(where)
                t = where
                if t == right:
                    break
            cuts.append(right)
        return own_left - own0, (own_left if landed else None), tuple(cuts)

    def _outer(self, crossings, tick):
        """Layer one: ADR-107's own partition, over the jump nodes that
        do not depend on the driven coordinate."""
        if not self.reading.outer.jumps:
            return (0.0, 1.0)
        return self.reading.outer._partition(
            self.start, self.delta, self.described, self.coordinate,
            crossings, tick, self.forced, self._outer_paths,
            closed=self._closed_right)

    def _outer_branches(self, left, right):
        if not self.reading.outer.jumps:
            return {}
        return self.reading.outer._branches(
            self.start, self.delta, (left + right) / 2.0,
            len(self.reading.outer.jumps), self.described, self.coordinate,
            self.forced, self._outer_paths)

    ##############################################
    # The branches at a piece's LEFT END

    def _decide(self, t, right, own_left, outer_branches):
        """Every dependent node's branch at the piece's left end, in the
        graph's postorder, with the driven coordinate at its RETAINED
        value and every other source at `t`.

        A node whose level sits exactly on a surface takes the branch its
        OPERATOR gives; if the level then LEAVES the surface into the
        other branch's region, it is flipped there -- a zero-length
        piece -- and every branch is decided again. A node flipped twice
        is a sliding mode and refuses the tick.
        """
        forced = {}
        for _attempt in range(2 * len(self.reading.dependent) + 1):
            branches, sitting = self._tentative(t, own_left, outer_branches,
                                                forced)
            flip = None
            for jump in self.reading.dependent:
                if jump.placeholder not in sitting:
                    continue
                surface = sitting[jump.placeholder]
                probe = self._probe(jump, surface, t, right, own_left,
                                    branches)
                if probe is None:
                    continue
                # The branch of the region the level leaves the surface
                # INTO -- the one immediately on that side -- and never
                # the branch at the probe itself. A `floor` whose level
                # departs downward from `k` enters `(k - 1, k)` whatever
                # the sample that showed it moving reached, and a piece
                # is integrated under the branch at its own LEFT END: on
                # a gate that changes the rate rather than holding the
                # part, that sample is several surfaces away and its
                # branch is not this piece's.
                wanted = _branch_of(jump, math.nextafter(surface, probe))
                if wanted != branches[jump.placeholder]:
                    flip = (jump, wanted)
                    break
            if flip is None:
                return branches
            jump, wanted = flip
            if jump.placeholder in forced:
                raise _chattering(self.described, self.coordinate, jump)
            forced[jump.placeholder] = wanted
        raise _chattering(self.described, self.coordinate,
                          self.reading.dependent[0])

    def _tentative(self, t, own_left, outer_branches, forced):
        branches = dict(outer_branches)
        # Kept alive for the rest of the walk (see `__init__`): its
        # `id()` is this piece's key, and that key must never be handed
        # to a later, unrelated dict.
        self._live_branches.append(branches)
        sitting = {}
        for jump in self.reading.dependent:
            level = self._level(jump, t, own_left, branches)
            if _on_surface(jump, level):
                sitting[jump.placeholder] = level
            branches[jump.placeholder] = forced.get(
                jump.placeholder, _branch_of(jump, level))
        return branches, sitting

    def _probe(self, jump, surface, t, right, own_left, branches):
        """The level's value at the FIRST point of the piece at which it
        differs from the surface it sits on -- an inequality between two
        evaluated floats, with no tolerance in it."""
        if self._constant_contact(jump, t, right, own_left, branches):
            return None
        base = self._skeleton(t, branches)
        for step in range(1, _SUBDIVISIONS + 1):
            s = t + (right - t) * step / _SUBDIVISIONS
            own = own_left + (self._skeleton(s, branches) - base)
            level = self._level(jump, s, own, branches)
            if level != surface:
                if self._constant_contact(jump, t, s, own_left, branches):
                    continue
                return level
        return None

    def _constant_contact(self, jump, left, right, own_left, branches):
        if getattr(self.delta, 'curved', False):
            return False
        # A stationary threshold keeps its existing point-evaluation path.
        if not any(self.delta.get(name, 0.0)
                   for name in free_names(as_node(jump.argument))):
            return False
        from .contact_proof import constant_contact
        values = _along(self.start, self.delta, left)
        values.update(branches)
        return constant_contact(as_node(self.plan.skeleton),
                                as_node(jump.argument), values, self.delta,
                                self.own, own_left, right-left)

    ##############################################
    # The FIRST surface strictly inside the piece

    def _first_cut(self, t, right, own_left, branches, own_at):
        found = []
        for jump in self.reading.dependent:
            crossing = self._crossing(jump, t, right, own_left, branches,
                                      own_at)
            if crossing is not None:
                found.append((crossing[0], crossing[1], jump))
        if not found:
            return None
        first = min(where for where, _level, _jump in found)
        # Two dependent nodes crossing at one fraction are ONE cut, and
        # each takes its far side.
        crossed = [(level, jump) for where, level, jump in found
                   if where - first <= _CROSSING_TOLERANCE]
        return first, crossed

    def _crossing(self, jump, t, right, own_left, branches, own_at):
        if getattr(self.delta, 'curved', False):
            return self._searched(jump, t, right, own_left, branches, own_at)
        if jump.affine and self.reading.shape in _AFFINE:
            return self._solved(jump, t, right, own_left, own_at(right),
                                branches, closed=self._closed_right and right == 1.0)
        if jump.shape is None or self.reading.shape is None:
            return self._searched(jump, t, right, own_left, branches, own_at)
        # At least one of the two is KINKED and neither is curved, so the
        # piece is SOLVED on sub-intervals. The SKELETON's breakpoints
        # come first, because they are what make the driven coordinate's
        # own path `own_at` affine at all; the LEVEL's ride `own_at`, so
        # they are located INSIDE each skeleton sub-piece, with `own_at`
        # evaluated at that sub-piece's two ends (design.md 4.4 (b)).
        outer = (t,) + self._skeleton_cuts(t, right, branches) + (right,)
        for index, (left, stop) in enumerate(zip(outer, outer[1:])):
            own_low = own_left if left == t else own_at(left)
            own_high = own_at(stop)
            inner = (left,) + self._level_cuts(
                jump, left, stop, own_low, own_high, branches) + (stop,)
            for step, (low_t, high_t) in enumerate(zip(inner, inner[1:])):
                # Left to right, and the FIRST surface strictly inside
                # the PIECE wins -- `_first_cut`'s own rule. The right
                # end is inclusive for every sub-piece but the last, and
                # the left end is exclusive throughout, which is
                # `_searched`'s "the surface a piece STARTS on is not one
                # it crosses".
                found = self._solved(
                    jump, low_t, high_t,
                    own_low if low_t == left else own_at(low_t),
                    own_high if high_t == stop else own_at(high_t),
                    branches,
                    closed=(self._closed_right and right == 1.0) or not (
                        index == len(outer) - 2 and step == len(inner) - 2))
                if found is not None:
                    return found
        return None

    def _solved(self, jump, left, right, own_low, own_high, branches,
                closed=False):
        """The first surface of `jump` an AFFINE stretch reaches, solved
        from the stretch's two endpoint values."""
        low = self._level(jump, left, own_low, branches)
        high = self._level(jump, right, own_high, branches)
        if high == low:
            # A level that does not MOVE crosses nothing.
            return None
        if self._constant_contact(jump, left, right, own_low, branches):
            return None
        found = [level for level
                 in _surfaces(jump, low, high, self.described,
                              self.coordinate, inclusive=closed)
                 if not (closed and level == low)]
        if not found:
            return None
        return min(((left + (right - left) * (level - low) / (high - low),
                     level) for level in found),
                   key=lambda entry: entry[0])

    def _skeleton_cuts(self, left, right, branches):
        """The SKELETON's kink breakpoints strictly inside `[left,
        right]`, under this piece's branch reading."""
        if not self.reading.kinks or getattr(self.delta, 'curved', False):
            return ()

        def at(t):
            values = _along(self.start, self.delta, t)
            values.update(branches)
            return values

        return self.reading.kinks.between(at, left, right)

    def _level_cuts(self, jump, left, right, own_low, own_high, branches):
        """A KINKED level's own breakpoints inside ONE skeleton
        sub-piece, where the driven coordinate's path is affine and so
        reads by interpolation between its two ends."""
        if jump.kinks is None:
            return ()
        span = right - left

        def at(t):
            values = _along(self.start, self.delta, t)
            values[self.own] = (own_low if span == 0.0 else
                                own_low + (own_high - own_low)
                                * (t - left) / span)
            values.update(branches)
            return values

        return jump.kinks.between(at, left, right)

    def _searched(self, jump, t, right, own_left, branches, own_at):
        """A level that is not affine along the path: sampled, bracketed
        and bisected on the same three tolerances a jump search already
        uses, and stopped at the FIRST surface it reaches."""
        width = (right - t) / _SUBDIVISIONS
        previous = self._level(jump, t, own_left, branches)
        for step in range(1, _SUBDIVISIONS + 1):
            s = t + width * step
            level = self._level(jump, s, own_at(s), branches)
            if level == previous:
                # A level that does not MOVE crosses nothing. Worth
                # saying here and nowhere else: a dependent node whose
                # branch holds the driven coordinate still sits exactly
                # on the surface it was landed at for the whole piece,
                # and an inclusive search would report that surface as
                # reached over and over.
                continue
            found = [surface for surface
                     in _surfaces(jump, previous, level, self.described,
                                  self.coordinate, inclusive=True)
                     # The surface a sub-interval STARTS on is not one it
                     # crosses. At the piece's left end that surface is
                     # `_decide`'s to answer, and at an interior sample
                     # it was reached in the sub-interval before and
                     # reported there -- the far-side landing leaves the
                     # coordinate reading the far branch, so a level that
                     # walks on from a surface it was placed at is
                     # LEAVING it.
                     if surface != previous]
            # `_surfaces` counts upward, so the surface the path reaches
            # FIRST is the one nearest the sample it starts from:
            # `found[0]` is the LAST one a DESCENDING level crosses, and
            # cutting there would integrate everything before it under a
            # branch the path had already left.
            for surface in sorted(found,
                                  key=lambda one: abs(one - previous)):
                if level == surface:
                    # A sample that IS on the surface is the crossing,
                    # at that sample; there is nothing to bisect toward.
                    where = s
                else:
                    where = self._bisect(jump, surface, previous, s - width,
                                         s, branches, own_at)
                # Every crossing strictly inside the piece is returned,
                # one a hair from its left end included: folding that one
                # away would integrate the piece under the near-side
                # branch and drive the part through its gap, which
                # design.md section 3's rule (d) forbids and the solved
                # path never does. It is not rule (c)'s case either --
                # a dial a hair SHORT of its surface, where a rest
                # default or a restore leaves one, is not ON it, so
                # `_decide` has nothing to flip.
                if where > t:
                    return where, surface
            previous = level
        return None

    def _bisect(self, jump, level, below, low, high, branches, own_at):
        """The bracket `[low, high]` narrowed onto `level`.

        `below` is the level at `low`, and `_searched` has already
        excluded a surface EQUAL to it, so the sign test below brackets
        something: a `below` of zero would put every round in the `else`
        arm and collapse the answer onto `high`.
        """
        below = below - level
        for _round in range(_BISECTION_ROUNDS):
            if high - low <= _CROSSING_TOLERANCE:
                break
            middle = (low + high) / 2.0
            here = self._level(jump, middle, own_at(middle), branches) - level
            if here == 0.0 or (here < 0.0) != (below < 0.0):
                high = middle
            else:
                low, below = middle, here
        return (low + high) / 2.0

    ##############################################
    # The FAR-SIDE landing

    def _land(self, crossed, where, own_left, own_star, branches):
        """After a cut the driven coordinate is placed at the nearest
        representable value on the FAR side of the surface.

        ADR-108's "committed AT its bound exactly", transposed to a
        surface that is not stated in the coordinate's own units: the
        segment's arithmetic finds the landing, and the landing is then
        walked to the adjacent float. Where the piece did NOT move the
        coordinate there is nothing to walk -- the level crossed by the
        sources' motion while the gate held, and the coordinate stands
        where it stood.
        """
        if own_star == own_left:
            return own_star
        direction = math.copysign(1.0, own_star - own_left)
        landing = own_star
        for _level, jump in crossed:
            landing = self._far_side(jump, where, landing, direction,
                                     branches)
        return landing

    def _far_side(self, jump, where, own_star, direction, branches):
        near = branches[jump.placeholder]

        def branch_at(value):
            return _branch_of(jump, self._level(jump, where, value, branches))

        # The sources are now fixed at the crossing. Their moving threshold
        # may have OVERTAKEN the driven coordinate, so the coordinate's travel
        # is not necessarily the local near-to-far direction. Bracket the
        # branch change locally in either direction before the ordinal walk.
        # Never accept a candidate on faith: one end must read the incoming
        # branch and the other must not. Probe the old direction first so
        # stationary-threshold landings retain their exact existing floats.
        if any(self.delta.get(name, 0.0)
               for name in free_names(as_node(jump.argument))):
            on_near = branch_at(own_star) == near
            step = math.ulp(own_star)
            oriented = None
            for power in range(_WALK_STRIDES):
                for side in (direction, -direction):
                    candidate = own_star + side * step * (2 ** power)
                    if (branch_at(candidate) == near) != on_near:
                        oriented = side if on_near else -side
                        break
                if oriented is not None:
                    break
            if oriented is None:
                raise _unlanded(self.described, self.coordinate, jump)
            direction = oriented
        return far_side_of(
            branch_at, near, own_star, direction,
            lambda: _unlanded(self.described, self.coordinate, jump))

    ##############################################
    # Evaluation

    def _skeleton(self, t, branches):
        """Only what moves along this walk's path is evaluated
        (design.md section 3): the skeleton's structure is decided once,
        on this piece's first point, and every later point of the SAME
        piece -- the same `branches` dict, by identity -- walks only the
        nodes that move."""
        values = _along(self.start, self.delta, t)
        values.update(branches)
        key = id(branches)
        if self._skeleton_bound != key:
            self._skeleton_bound = key
            evaluate = self._skeleton_path.bind
        else:
            evaluate = self._skeleton_path.at
        if self.law_edge is None:
            return evaluate(values)
        return _law_call(self.law_edge, self.coordinate, evaluate, values)

    def _level(self, jump, t, own_value, branches):
        """The same mechanism for a DEPENDENT jump's level: the driven
        coordinate is MOVING here (design.md section 3.2) -- it is handed
        its own value at every point -- so it is in the path value's
        moving names, added explicitly in `__init__` because `self.delta`
        deliberately zeroes it."""
        values = _along(self.start, self.delta, t)
        values[self.own] = own_value
        values.update(branches)
        path = self._level_paths[jump.placeholder]
        key = id(branches)
        bind = self._level_bound.get(jump.placeholder) != key
        if bind:
            self._level_bound[jump.placeholder] = key
        return _leveled(lambda: path.bind(values) if bind else path.at(values),
                        jump, self.described, self.coordinate)


##############################################
# A selection: blocks, selectors, switched sources


# The jump primitives whose ZERO BRANCH is held over an INTERVAL of the
# level quantity, and which can therefore make a source SWITCHED: `floor`
# over `[0, 1)`, `ceil` over `(-1, 0]`, a remainder's quotient over
# `(-1, 1)` and a comparison over the whole of its false side. `sign` is
# the one that does NOT qualify -- `_branch_of` returns `0.0` for it only
# where the level is EXACTLY zero, one point and not an interval -- so a
# `sign`-gated source is never switched, and a cycle whose only gate is a
# `sign` is refused at construction rather than at the first tick
# (design.md section 2).
_FOLDABLE = ('floor', 'ceil', '%') + tuple(_COMPARISONS)


_FOLDED_TICK_CACHE = ContextVar('folded_tick_cache', default=None)
_FOLDED_CACHE_LIMIT = 256


@contextmanager
def _folded_tick_cache():
    """Keep successful structural folds only for this running tick."""
    token = _FOLDED_TICK_CACHE.set(OrderedDict())
    try:
        yield
    finally:
        _FOLDED_TICK_CACHE.reset(token)


def _fold_key(root, substitution):
    """Prove an exact finite builtin-numeric substitution without coercing
    author objects. None leaves the original fold responsible for errors."""
    if type(root) is not ExpressionNode or type(substitution) is not dict:
        return None
    try:
        if any(type(name) is not str or type(value) not in
               (bool, int, float) for name, value in substitution.items()):
            return None
        values = tuple(sorted((name, struct.pack('!d', float(value)))
                              for name, value in substitution.items()))
        if any(not math.isfinite(struct.unpack('!d', bits)[0])
               for _, bits in values):
            return None
        return root, values
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def _folded(root, substitution):
    cache = _FOLDED_TICK_CACHE.get()
    key = _fold_key(root, substitution) if cache is not None else None
    if key is not None:
        hit = cache.get(key)
        if hit is not None:
            cache.move_to_end(key)
            return hit
    result = _folded_uncached(root, substitution)
    if key is not None:
        cache[key] = result
        if len(cache) > _FOLDED_CACHE_LIMIT:
            cache.popitem(last=False)
    return result


def _folded_uncached(root, substitution):
    """`root` with every placeholder in `substitution` replaced by the
    number it stands for, and the arithmetic then folded:
    `x*0 -> 0`, `0*x -> 0`, `0/x -> 0`, `0+y -> y`, `y+0 -> y`,
    `y-0 -> y`, `0-y -> -y`.

    Monotone in the set of names sent to ZERO: every rule either removes
    names or keeps exactly the names its operand had, and a call's reads
    are the union of its arguments', so zeroing one more placeholder can
    never ADD a read. That is what makes ONE all-zero fold the minimum
    over every selector assignment (design.md section 2).
    """
    replaced = {}

    def is_zero(node):
        return node.kind == 'num' and float(node.text) == 0.0

    for node in postorder([root]):
        if node.kind == 'name' and node.text in substitution:
            replaced[node] = ExpressionNode(
                'num', text=repr(float(substitution[node.text])))
            continue
        if not node.children:
            continue
        children = tuple(replaced.get(child, child) for child in node.children)
        if node.kind == 'binop' and node.op == '*' and any(map(is_zero,
                                                               children)):
            replaced[node] = _ZERO
        elif node.kind == 'binop' and node.op == '/' and is_zero(children[0]):
            replaced[node] = _ZERO
        elif node.kind == 'binop' and node.op == '+' and is_zero(children[0]):
            replaced[node] = children[1]
        elif node.kind == 'binop' and node.op in ('+', '-') \
                and is_zero(children[1]):
            replaced[node] = children[0]
        elif node.kind == 'binop' and node.op == '-' and is_zero(children[0]):
            replaced[node] = ExpressionNode('unary', '-', (children[1],))
        elif children != node.children:
            replaced[node] = ExpressionNode(node.kind, node.op, children,
                                            node.text)
    return replaced.get(root, root)


_ZERO = ExpressionNode('num', text='0')


def _reads_under(plan, substitution):
    """Every coordinate a law still READS with `substitution`'s
    placeholders holding the branches it names: the folded skeleton's
    free names, with every surviving placeholder followed into its own
    folded level quantity, transitively."""
    by_name = {jump.placeholder: jump for jump in plan.jumps}
    pending = list(free_names(_folded(as_node(plan.skeleton), substitution)))
    seen, found = set(), set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        jump = by_name.get(name)
        if jump is None:
            found.add(name)
            continue
        pending.extend(free_names(
            _folded(as_node(jump.argument), substitution)))
    return found


def _selectors(plan, determined):
    """A plan's SELECTORS: the jump nodes whose LEVEL QUANTITY reads no
    coordinate in `determined` -- a placeholder standing in that level
    resolved into the jump it replaced, transitively.

    Upward closed along the nesting for `_dependence`'s own reason: a
    placeholder stands for exactly the subtree it replaced, so a node
    whose level names a non-selector placeholder is itself not one. The
    plan's jumps are in the graph's POSTORDER, so an inner node is
    decided before the node it sits in.
    """
    reaches = {}
    found = []
    for jump in plan.jumps:
        names = free_names(as_node(jump.argument))
        touches = any(name in determined for name in names) or \
            any(reaches.get(name, False) for name in names)
        reaches[jump.placeholder] = touches
        if not touches:
            found.append(jump)
    return tuple(found)


class _Block:
    """A nontrivial strongly connected component of the program's
    dependency graph, and what a selection does to it.

    Its members are ORDINARY law edges; the block is what carries them
    through the program as ONE entry, so `_ordered` contracts the cycle
    and everything in `run.py` goes on meeting the program through the
    `Edge` interface it already calls.
    """

    __slots__ = ('members', 'gives', 'names', 'selectors', 'plans',
                 'unconditional', 'switched')

    def __init__(self, members, nodes):
        self.members = tuple(members)
        self.gives = tuple(member.gives[0] for member in self.members)
        self.names = tuple(nodes[key].name for key in self.gives)
        determined = frozenset(self.names)
        by_name = {name: key for name, key in zip(self.names, self.gives)}
        selectors, plans, unconditional, switched = [], [], [], []
        for member in self.members:
            plan = member.plans[0] if member.plans else None
            if plan is None:
                # A law with no jump in it carries no selector at all, so
                # everything it reads in the block is unconditional.
                selectors.append(())
                plans.append(None)
                own = member.gives[0]
                unconditional.append(frozenset(
                    key for key in member.needs
                    if key in self.gives and key != own))
                switched.append(frozenset())
                continue
            own = member.gives[0]
            found = _selectors(plan, determined)
            selectors.append(found)
            plans.append(JumpPlan(plan.skeleton, found))
            zero = {jump.placeholder: 0.0 for jump in found
                    if jump.primitive in _FOLDABLE}
            # A read of the member's OWN driven end is ADR-121's
            # self-read, not a wait on anything else, and is excluded
            # from both sets exactly as `_ordered` excludes it.
            whole = frozenset(by_name[name] for name in _reads_under(plan, {})
                              if name in by_name) - {own}
            least = frozenset(by_name[name] for name
                              in _reads_under(plan, zero)
                              if name in by_name) - {own}
            unconditional.append(least)
            switched.append(whole - least)
        self.selectors = tuple(selectors)
        self.plans = tuple(plans)
        self.unconditional = tuple(unconditional)
        self.switched = tuple(switched)

    def __repr__(self):
        return f'<block of {", ".join(self.names)}>'

    ##############################################
    # Construction

    def unconditional_cycle(self):
        """The members whose UNCONDITIONAL dependencies still form a
        cycle, or `()`.

        Present on every piece, so it is refused at construction with the
        message a plain cycle of two ordinary laws has always had.
        """
        remaining = list(range(len(self.members)))
        resolved = set()
        while remaining:
            ready = [index for index in remaining
                     if all(key in resolved
                            for key in self.unconditional[index]
                            if key != self.gives[index])]
            if not ready:
                return tuple(self.members[index] for index in remaining)
            for index in ready:
                resolved.add(self.gives[index])
            remaining = [index for index in remaining if index not in ready]
        return ()

    ##############################################
    # The tick

    def increments(self, values, deltas, crossings, tick, landings):
        """The block's contribution to each of its coordinates over one
        stretch: the selectors located FIRST, and then the members run
        PIECE BY PIECE in the order each piece's own selection gives
        (design.md section 3)."""
        starts, steps = [], []
        for member in self.members:
            starts.append({name: values[key] for name, key
                           in zip(member.names, member.needs)})
            steps.append({name: deltas[key] for name, key
                          in zip(member.names, member.needs)})
        located = None if crossings is None else []
        cuts = self._partition(starts, steps, located, tick)
        advanced = {key: values[key] for key in self.gives}
        total = {key: 0.0 for key in self.gives}
        landed = set()
        orders = {}
        for left, right in zip(cuts, cuts[1:]):
            forced = self._forced(starts, steps, (left + right) / 2.0)
            vector = tuple(tuple(sorted(entry.items())) for entry in forced)
            order = orders.get(vector)
            if order is None:
                order = orders[vector] = self._order(forced, left, right)
            held = dict(advanced)
            piece = {}
            for index in order:
                member = self.members[index]
                own = self.gives[index]
                start, delta = {}, {}
                for name, key in zip(member.names, member.needs):
                    if key in held:
                        start[name] = held[key]
                        delta[name] = piece.get(key, 0.0)
                    else:
                        start[name] = values[key] + deltas[key] * left
                        delta[name] = deltas[key] * (right - left)
                found = None if located is None else []
                increment, landing = _integrated(
                    member, start, delta, found, tick, forced[index])
                piece[own] = increment
                total[own] += increment
                if landing is None:
                    advanced[own] = advanced[own] + increment
                else:
                    advanced[own] = landing
                    landed.add(own)
                if found:
                    width = right - left
                    located.extend(replace(entry, t=left + entry.t * width)
                                   for entry in found)
        if located:
            # In the order the path meets them, as ADR-107's own
            # partition reports a law's: a selector's crossing is
            # located over the whole stretch and a member's own is
            # rescaled out of its piece, and the listing must not depend
            # on which of the two was computed first.
            located.sort(key=lambda entry: entry.t)
            crossings.extend(located)
        if landings is not None:
            for key in landed:
                # What the block reports is the ABSOLUTE value it has
                # advanced the coordinate to by the stretch's END -- the
                # landing plus every later piece's increment -- because
                # `Run._landed` commits a reported landing absolutely and
                # would otherwise discard the motion after it.
                landings[key] = advanced[key]
        return [(key, total[key]) for key in self.gives]

    def _partition(self, starts, steps, crossings, tick):
        """The stretch cut at every crossing of every selector of every
        member, in the members' own order and each member's postorder."""
        cuts = [0.0, 1.0]
        for index, plan in enumerate(self.plans):
            if plan is None or not plan.jumps:
                continue
            member = self.members[index]
            found = None if crossings is None else []
            located = plan._partition(starts[index], steps[index],
                                      member.description, member.driven[0],
                                      found, tick)
            if found:
                crossings.extend(found)
            if len(located) > 2:
                cuts = _merged(cuts, list(located[1:-1]))
        return cuts

    def _forced(self, starts, steps, where):
        """Every selector's branch, read at one point of the stretch."""
        found = []
        for index, plan in enumerate(self.plans):
            if plan is None or not plan.jumps:
                found.append({})
                continue
            member = self.members[index]
            found.append(plan._branches(
                starts[index], steps[index], where, len(plan.jumps),
                member.description, member.driven[0]))
        return found

    def _order(self, forced, left, right):
        """The members of this piece, ordered over the dependencies its
        own selection leaves ACTIVE."""
        active = []
        for index, member in enumerate(self.members):
            plan = member.plans[0] if member.plans else None
            if plan is None:
                active.append(self.unconditional[index])
                continue
            reads = _reads_under(plan, forced[index])
            active.append(frozenset(
                key for name, key in zip(self.names, self.gives)
                if name in reads))
        remaining = list(range(len(self.members)))
        resolved, order = set(), []
        while remaining:
            ready = [index for index in remaining
                     if all(key in resolved for key in active[index]
                            if key != self.gives[index])]
            if not ready:
                raise UnsupportedLaw(self._refused(remaining, forced,
                                                   left, right))
            for index in ready:
                order.append(index)
                resolved.add(self.gives[index])
            remaining = [index for index in remaining if index not in ready]
        return tuple(order)

    def _refused(self, remaining, forced, left, right):
        branches = []
        for index in remaining:
            for jump in self.selectors[index]:
                branches.append(f'{self.names[index]}: {jump.primitive} on '
                                f'{jump.argument} reads '
                                f'{forced[index][jump.placeholder]!r}')
        stuck = ', '.join(self.members[index].description
                          for index in remaining)
        return (f'over the piece [{left!r}, {right!r}] of this tick the '
                f'relations {stuck} form a cycle the run cannot order: each '
                f'waits on a coordinate another determines, and the '
                f'selection this piece was read under leaves every '
                f'dependency on this cycle active. The selectors read '
                f'{"; ".join(branches) or "nothing"}. The tick committed '
                f'nothing: the bank, the tick count and the tree stand as '
                f'they were.')

    def cuts(self, values, deltas, index):
        """The breakpoints a block puts on the path for one of its
        coordinates: the selector partition, with each member's own cuts
        inside each piece.

        `Run._locate` reaches this only through the AFFINE path, and a
        block's gives are never affine, so nothing calls it today. It is
        defined rather than left to raise because `_piecewise` is
        meaningful over it the day a later cycle classifies a block give
        as affine under a fixed branch vector.
        """
        starts, steps = [], []
        for member in self.members:
            starts.append({name: values[key] for name, key
                           in zip(member.names, member.needs)})
            steps.append({name: deltas[key] for name, key
                          in zip(member.names, member.needs)})
        return self._partition(starts, steps, None, 0)


def _integrated(member, start, delta, crossings, tick, forced):
    """One block member over one piece: `(increment, landing)`, by the
    machinery that already governs it -- ADR-107's partition and
    ADR-121's walk -- with its selectors FORCED."""
    plan = member.plans[0] if member.plans else None
    if plan is None:
        graph = member.graphs[0]
        end = {name: start[name] + delta[name] for name in start}
        return (_evaluated_law(member, member.driven[0], graph, end)
                - _evaluated_law(member, member.driven[0], graph, start)), None
    reading = member.retained[0] if member.retained else None
    if reading is None:
        return plan.increment(start, delta, member.description,
                              member.driven[0], crossings, tick,
                              forced, member), None
    return reading.increment(start, delta, member.description,
                             member.driven[0], crossings, tick, forced,
                             member)


##############################################
# What the program is made of


class Edge:
    """One step of the program: what it reads, what it determines, and
    how.

    `needs` and `gives` are keys into the program's node table. `gives`
    is empty for a CHECK, which determines nothing and only compares what
    its formula predicts with what its coordinate received -- the one
    place a conflict can be detected in this cycle.
    """

    __slots__ = ('kind', 'needs', 'gives', 'graphs', 'plans', 'driven',
                 'names', 'factors', 'constant', 'slot_key', 'description',
                 'stated_by', 'shapes', 'kinks', 'affine', 'retained',
                 'block', 'low', 'high', 'lower_graph', 'upper_graph',
                 'lower_path', 'upper_path')

    def __init__(self, kind, needs, gives, description, stated_by,
                 graphs=(), plans=(), driven=(), names=(), factors=(),
                 constant=0.0, slot_key=None, block=None, low=None, high=None,
                 lower_graph=None, upper_graph=None, lower_path=None,
                 upper_path=None):
        self.kind = kind
        # The `_Block` reading for a compound BLOCK edge, and `None` for
        # every other kind: a block is ONE entry of the program, so
        # `_ordered` contracts the cycle and `run.py` meets it through
        # the interface it already calls.
        self.block = block
        self.low = low
        self.high = high
        self.lower_graph = lower_graph
        self.upper_graph = upper_graph
        self.lower_path = lower_path
        self.upper_path = upper_path
        self.needs = tuple(needs)
        self.gives = tuple(gives)
        self.graphs = tuple(graphs)
        # Empty for a law with no jump in it at all, so `increments` can
        # tell the two apart in one test and a continuous law pays
        # nothing for this cycle (design.md section 12).
        self.plans = tuple(plans)
        # The driven coordinates' qualified ids, aligned with `gives`,
        # computed here so a crossing entry costs a tuple and no lookup.
        self.driven = tuple(driven)
        self.names = tuple(names)
        self.factors = tuple(factors)
        self.constant = constant
        self.slot_key = slot_key
        self.description = description
        self.stated_by = stated_by
        # One SHAPE per DRIVEN END, aligned with `gives`: how this edge's
        # value moves in its sources along the tick's path, so a stop on
        # that end is SOLVED (affine: one division; kinked: one division
        # per sub-interval between its kinks) or searched (`None`). A
        # wiring and a formula are linear by construction; a law is read
        # off its graph, or off its SKELETON where it carries a jump
        # plan, whose branch placeholders are constants on a piece.
        self.shapes = tuple(self._end_shapes())
        # The KINKS of a KINKED driven end -- of its SKELETON where it
        # carries a jump plan, of its whole graph where it does not --
        # compiled once, for `cuts` to sub-divide a stop's localization
        # at. `None` for every end that is not kinked.
        self.kinks = tuple(self._end_kinks())
        # The TWO-VALUED flag the export spec defines and
        # `_published_edge` carries unchanged: a KINKED end publishes
        # `False`, because a consumer that has not learned to cut at a
        # kink must go on searching it rather than interpolating THROUGH
        # it. The third value never leaves this runtime.
        self.affine = tuple(shape in _AFFINE for shape in self.shapes)
        # The driven ends this edge's own law READS -- the `gives` whose
        # id is also one of its `needs` -- each with the two-layer
        # reading of its plan, decided here at compile time. EMPTY for
        # every other edge, which is the one test `increments` makes
        # before taking ADR-107's path unchanged.
        self.retained = tuple(self._retained_ends())

    def _retained_ends(self):
        if self.kind != 'law' or not self.plans:
            return ()
        found = [None] * len(self.gives)
        reads = False
        for index, key in enumerate(self.gives):
            plan = self.plans[index]
            if plan is None or key not in self.needs:
                continue
            found[index] = plan.retained(self.driven[index])
            reads = True
        return tuple(found) if reads else ()

    def _end_kinks(self):
        for index, shape in enumerate(self.shapes):
            plan = self.plans[index] if self.plans else None
            if shape != 'kinked':
                yield None
            elif plan is not None:
                yield _KinkCuts(plan.skeleton)
            elif self.graphs[index] is None:
                yield None
            else:
                yield _KinkCuts(self.graphs[index])

    def _end_shapes(self):
        if self.kind in ('play', 'follow'):
            return [None]
        if self.kind == 'block':
            # A block's value is piecewise in the SELECTOR partition and
            # RE-ORDERED across it, so a stop on one of its coordinates
            # is searched, never solved.
            #
            # `cut-at-the-kink` does NOT lift this, and the reason is
            # that it is a different obstruction: a block has no single
            # expression at all until a branch vector is fixed, and the
            # ORDER its members run in may differ from piece to piece, so
            # classifying a give would mean classifying it per branch
            # vector AND proving the order stable on the piece -- ADR-122
            # territory, not a kink in an expression (design.md 7).
            return [None] * len(self.gives)
        if self.kind != 'law':
            return ['affine'] * len(self.gives)
        found = []
        for index, graph in enumerate(self.graphs):
            plan = self.plans[index] if self.plans else None
            if plan is not None:
                found.append(_shape_of(as_node(plan.skeleton)))
            elif graph is None:
                # A constant law has zero slope everywhere, which is
                # affine and moves nothing.
                found.append('constant')
            else:
                found.append(_shape_of(as_node(graph)))
        return found

    def __repr__(self):
        return f'<{self.kind} edge {self.description}>'

    ##############################################
    # Evaluation

    def _inputs(self, values, deltas=None):
        """The graph's free names bound to the values its sources hold,
        optionally advanced by the tick's increments."""
        if deltas is None:
            return {name: values[key]
                    for name, key in zip(self.names, self.needs)}
        return {name: values[key] + deltas[key]
                for name, key in zip(self.names, self.needs)}

    def values(self, values):
        """What this edge's targets hold at the committed state."""
        if self.kind == 'law':
            inputs = self._inputs(values)
            return [(key, _evaluated_law(self, driven, graph, inputs))
                    for key, driven, graph in zip(self.gives, self.driven,
                                                  self.graphs)]
        if self.kind == 'wiring':
            factor = self.factors[0]
            return [(self.gives[0], values[self.needs[0]] * factor)]
        if self.kind == 'formula':
            return [(self.gives[0], self._linear(values))]
        return []

    def increments(self, values, deltas, crossings=None, tick=0,
                   landings=None):
        """What this edge's targets MOVE BY over the tick.

        A law with no jump in it is the difference of two exact
        evaluations, which is what makes a kink exact -- and that is the
        FIRST thing tested here, so a continuous law pays nothing for
        the jump machinery. A law that jumps takes its plan, which cuts
        the tick at every crossing and sums the pieces.

        A law that READS the coordinate it drives is walked piece by
        piece instead, and REPORTS into `landings` the absolute value
        that end holds at the tick's end where at least one cut placed
        it: the run commits that float rather than `value + delta`,
        exactly where it commits a stop at its bound.
        """
        if hasattr(deltas, 'motions'):
            from .trajectory import propagate
            return propagate(self, values, deltas, crossings, tick, landings)
        if self.kind == 'follow':
            from .trajectory import follow_increments
            return follow_increments(self, values, deltas, landings, tick)
        if self.kind == 'play':
            source, retained = self.needs
            old = values[retained]
            # A preceding play edge reports its exact absolute landing.
            # Consume it directly: reconstructing a large landing as
            # ``start + (landing - start)`` can lose a unit before the next
            # clearance projection sees it.
            end = (landings[source] if landings is not None
                   and source in landings
                   else values[source] + deltas[source])
            new = max(end - self.high, min(old, end - self.low))
            if landings is not None:
                landings[retained] = new
            return [(retained, new - old)]
        if self.kind == 'law':
            start = self._inputs(values)
            if not self.plans:
                end = self._inputs(values, deltas)
                return [(key,
                         _evaluated_law(self, driven, graph, end)
                         - _evaluated_law(self, driven, graph, start))
                        for key, driven, graph in zip(self.gives, self.driven,
                                                      self.graphs)]
            delta = {name: deltas[key]
                     for name, key in zip(self.names, self.needs)}
            end = self._inputs(values, deltas)
            retained = self.retained
            found = []
            for index, key in enumerate(self.gives):
                plan = self.plans[index]
                if plan is None:
                    graph = self.graphs[index]
                    found.append((key,
                                  _evaluated_law(self, self.driven[index],
                                                 graph, end)
                                  - _evaluated_law(self, self.driven[index],
                                                   graph, start)))
                    continue
                reading = retained[index] if retained else None
                if reading is None:
                    found.append((key, plan.increment(
                        start, delta, self.description, self.driven[index],
                        crossings, tick, law_edge=self)))
                    continue
                increment, landing = reading.increment(
                    start, delta, self.description, self.driven[index],
                    crossings, tick, law_edge=self)
                if landing is not None and landings is not None:
                    landings[key] = landing
                found.append((key, increment))
            return found
        if self.kind == 'block':
            return self.block.increments(values, deltas, crossings, tick,
                                         landings)
        if self.kind == 'wiring':
            return [(self.gives[0], deltas[self.needs[0]] * self.factors[0])]
        if self.kind == 'formula':
            return [(self.gives[0], self._linear(deltas, constant=0.0))]
        return []

    def cuts(self, values, deltas, index):
        """The breakpoints of the driven end at `index` along the tick's
        path, between which its value is affine in the fraction: the jump
        plan's own partition, and the KINKS of the law's skeleton.

        `()` where the end is affine over the whole tick -- no jump plan
        and no kink reached -- which is what keeps `Run._locate`'s
        one-division fast path exact.
        """
        if self.kind == 'block':
            return self.block.cuts(values, deltas, index)
        if self.kind != 'law':
            return ()
        plan = self.plans[index] if self.plans else None
        if plan is None and self.kinks[index] is None:
            return ()
        start = self._inputs(values)
        delta = {name: deltas[key]
                 for name, key in zip(self.names, self.needs)}
        if plan is None:
            # A law with NO jump node at all: its only breakpoints are
            # its own kinks, over the whole tick as one piece. Left
            # returning `()` here, `_locate` would divide straight
            # THROUGH the kink -- not a rounding error but a wrong stop.
            return self._kink_cuts(index, start, delta)
        reading = self.retained[index] if self.retained else None
        if reading is not None:
            # The walk unions the skeleton's kinks into its own cuts, in
            # the pieces its branch readings hold over.
            return reading.cuts(start, delta, self.description,
                                self.driven[index], law_edge=self)
        cuts = plan.cuts(start, delta, self.description, self.driven[index])
        if self.shapes[index] != 'kinked':
            return cuts
        # The skeleton reads the plan's BRANCH PLACEHOLDERS, which are
        # constant only within ONE piece of the plan's partition, so its
        # kinks are located inside each piece with that piece's branches
        # substituted, and the per-piece lists are unioned with the
        # plan's own cuts.
        kinks = self.kinks[index]
        found = []
        for left, right in zip(cuts, cuts[1:]):
            branches = plan._branches(
                start, delta, (left + right) / 2.0, len(plan.jumps),
                self.description, self.driven[index])

            def at(t, branches=branches):
                along = _along(start, delta, t)
                along.update(branches)
                return along

            found.extend(kinks.between(at, left, right))
        return tuple(_merged(list(cuts), found)) if found else cuts

    def _kink_cuts(self, index, start, delta):
        """A plan-less KINKED law's breakpoints over the whole tick."""
        found = self.kinks[index].between(
            lambda t: _along(start, delta, t), 0.0, 1.0)
        return tuple(_merged([0.0, 1.0], found)) if found else ()

    def _linear(self, held, constant=None):
        """The linear combination this formula edge states, in the
        direction the rest render resolved it.

        Forward, that is the formula itself. Backward into one term, it
        is the formula rearranged for that term -- exact, because a
        derived coordinate is a coefficient map and a constant, not an
        expression tree.
        """
        total = self.constant if constant is None else constant
        if self.slot_key in self.gives:
            for key, factor in zip(self.needs, self.factors):
                total = total + held[key] * factor
            return total
        # Backward: `gives` is the one term the formula solves for, and
        # `needs` carries the slot first, then the other terms.
        value = held[self.slot_key] - total
        own = None
        for key, factor in zip(self.needs, self.factors):
            if key == self.slot_key:
                continue
            if key == self.gives[0]:
                own = factor
                continue
            value = value - held[key] * factor
        return value / own

    def predicts(self, held, constant=None):
        """What a CHECK edge's formula says its coordinate should hold,
        or move by."""
        total = self.constant if constant is None else constant
        for key, factor in zip(self.needs, self.factors):
            if key == self.slot_key:
                continue
            total = total + held[key] * factor
        return total


def _evaluated(graph, inputs):
    if graph is None:
        # A law whose expression has no free coordinate -- a constant --
        # has zero slope everywhere, so it contributes nothing. It moves
        # nothing by JUMPING either, and untimed it legitimately pins its
        # driven coordinate, so it is not refused: the running reading
        # (the coordinate holds where the rest render put it) is the same
        # statement.
        return 0.0
    return graph.evaluate(inputs)


def _evaluated_law(edge, driven, graph, inputs):
    """One already-requested compiled law value, with its own refusal context.

    Do not wrap unrelated integration, Bound or final-pose failures: only a
    numeric domain failure while walking this law's graph is classified here.
    """
    if graph is None:
        return 0.0
    return _law_call(edge, driven, lambda values: _evaluated(graph, values),
                     inputs)


class Program:
    """A running root's relations, compiled once, in order.

    `identity` is what a snapshot is checked against: a digest of the
    root class, the bank's ids, the inputs' declarations and every edge's
    ends, direction and expression, so a snapshot cannot be restored into
    a tree whose kinematics have moved on.
    """

    def __init__(self, root, inputs, coordinates, nodes, edges, spans=(),
                 declared=None, bound_reads=None):
        self.root_class = type(root)
        self.inputs = tuple(inputs)
        self.coordinates = tuple(coordinates)
        # `{qualified id: (unit, domain)}` for every banked JOINT
        # coordinate, read off the port declaration once so the
        # published table needs no second walk of the tree.
        self.declared = dict(declared or {})
        # The bank plus every end a KEPT edge reads or gives --
        # `compile_program`'s only caller, already reduced to that
        # before this constructor runs. A coordinate no edge here
        # touches is not part of the program: its relation was left to
        # the ordinary enumeration, and nothing below -- `sources`,
        # `published`, `published_names`, `_refuse_unqualified` -- may
        # see it.
        self.nodes = nodes
        self.edges = tuple(edges)
        # Each time-source relation has an independent admission, not a
        # banked input. Its stable ID is the published edge's position;
        # the private key distinguishes equal clock reads in Python.
        self.time_drives = {}
        self.time_edges = {}
        for index, edge in enumerate(self.listed()):
            for key in edge.needs:
                if nodes[key].kind == 'clock':
                    identifier = f'@time:{index}'
                    self.time_drives[identifier] = key
                    self.time_edges[identifier] = index
        self.determiner = {key: edge for edge in self.edges
                           for key in edge.gives}
        # Every banked coordinate whose joint declares a range, each
        # bound a number, `None`, or a compiled graph over the
        # coordinate's own id.
        self.spans = tuple(spans)
        # Contact data is owned by this program, never by a process registry.
        # First occurrence in stable span/postorder determines wire indices.
        profiles = []
        indices = {}
        for _identifier, low, high, _unit in self.spans:
            for bound in (low, high):
                if not isinstance(bound, GraphValue):
                    continue
                for item in postorder([as_node(bound)]):
                    if item.kind != 'profile':
                        continue
                    content = item.value._content_bytes()
                    if content not in indices:
                        indices[content] = len(profiles)
                        profiles.append(item.value)
        self.profiles = tuple(profiles)
        self.profile_indices = indices
        self.sources = _reaching_inputs(self.nodes, self.edges,
                                       self.time_drives)
        # The bank's own ids, both ways. `Run` kept these; they moved
        # here with `values_of`/`deltas_of`, so the tick and the control
        # measurement address the program through one mapping.
        self.keys = {node.name: key for key, node in self.nodes.items()
                     if node.kind in ('input', 'bank')}
        self.bank_keys = frozenset(self.keys.values())
        self.source_keys = self.keys | self.time_drives
        self.time_prefixes = {
            key: self._sub_program((key,)) for key in self.bank_keys
            if self.time_drives.keys() & self.sources.get(key, frozenset())}
        # The compiled controls, in qualified-name order. Assigned by
        # `compile_program` after this constructor, because a control's
        # admission is checked against `sources`, which is computed
        # here. DELIBERATELY absent from `described()` below: a control
        # changes nothing the run computes, so a snapshot taken against
        # a program must not be refused because one was added or
        # removed.
        self.controls = ()
        # The CONSTRAINTS: one per bound that reads other coordinates,
        # built here because the sub-program is a filter of `self.edges`
        # and the candidates a union over `self.sources`, both of which
        # exist only now. Derived, with no decision in them, so a
        # document publishes neither (ADR-110).
        self.constraints = self._constraint_table(bound_reads or {})
        # A Bound reads the actual path of a coordinate just as a later
        # edge does.  Demand that path even when no edge consumes it;
        # otherwise its search has to replay the entire determiner prefix
        # at every sample.  The search still replays if no path is known.
        self._path_demand = frozenset(
            {key for edge in self.edges for key in edge.needs
             if key not in edge.gives}
            | {self.keys[read] for constraint in self.constraints.values()
               for read in constraint.reads})
        self.identity = hashlib.sha256(
            self.described().encode()).hexdigest()

    def _constraint_table(self, bound_reads):
        """`{(identifier, side): Constraint}` for every bound that reads
        other coordinates."""
        by_name = {node.name: key for key, node in self.nodes.items()}
        found = {}
        for (identifier, side), read_ids in bound_reads.items():
            graph = next(entry[1 if side == 'low' else 2]
                         for entry in self.spans if entry[0] == identifier)
            keys = [by_name[identifier]]
            keys.extend(by_name[read_id] for read_id in read_ids)
            candidates = sorted(
                frozenset().union(*(self.sources.get(key, frozenset())
                                    for key in keys)))
            found[(identifier, side)] = Constraint(
                identifier, side, graph, tuple(read_ids),
                self._sub_program(keys), tuple(candidates))
        return found

    def _sub_program(self, keys):
        """The compiled edges that determine `keys` and everything they
        need, in the program's own order: the SUB-PROGRAM a constraint's
        level is sampled over, so the sample arithmetic is the segment
        arithmetic, edge for edge."""
        needed = set(keys)
        chosen = []
        for edge in reversed(self.edges):
            if edge.kind == 'check':
                continue
            if any(key in needed for key in edge.gives):
                chosen.append(edge)
                needed.update(edge.needs)
        chosen.reverse()
        return tuple(chosen)

    def listed(self):
        """`self.edges` with every BLOCK expanded into its members,
        CONTIGUOUSLY and in the block's own deterministic order.

        The listing the identity, the placeholder minting and the
        published `edges` all walk, so the three cannot disagree about
        where a member sits. A program with no block returns exactly
        `self.edges`.
        """
        found = []
        for edge in self.edges:
            if edge.kind == 'block':
                found.extend(edge.block.members)
            else:
                found.append(edge)
        return found

    def described(self):
        """The canonical listing the identity is taken of, and what a
        message about the program prints.

        A BLOCK prints one `block` line naming its members' driven ids at
        the block's own position, and then each member's ORDINARY edge
        line contiguously: so the identity covers every member's ends,
        direction and expression exactly as it covers any other edge's,
        a program whose block membership changes has a different
        identity, and a program with NO block prints what it printed
        before, character for character.
        """
        lines = [f'root {self.root_class.__module__}.'
                 f'{self.root_class.__qualname__}',
                 ('profile-contact version=13' if self.profiles else
                  'follow version=12' if any(edge.kind == 'follow'
                                             for edge in self.edges)
                  else 'source-timing version=11')]
        for identifier, declaration in self.inputs:
            lines.append(f'input {identifier} dtype={declaration.dtype!r} '
                         f'scale={declaration.scale!r}')
        for identifier in self.coordinates:
            lines.append(f'coordinate {identifier}')
        for identifier, low, high, unit in self.spans:
            # A changed range changes the identity, so a snapshot cannot
            # be restored into a machine whose stops have moved.
            lines.append(f'span {identifier} {_written(low, self.profile_indices)} to '
                         f'{_written(high, self.profile_indices)} {unit or "units"}')
        for index, profile in enumerate(self.profiles):
            lines.append(f'profile {index} '
                         f'{hashlib.sha256(profile._content_bytes()).hexdigest()}')
        for edge in self.edges:
            if edge.kind == 'block':
                lines.append(
                    'block '
                    f'{[self.nodes[key].name for key in edge.gives]}')
                members = edge.block.members
            else:
                members = (edge,)
            for one in members:
                ends = (f'{[self.nodes[key].name for key in one.needs]} -> '
                        f'{[self.nodes[key].name for key in one.gives]}')
                if one.kind == 'law':
                    how = ' | '.join('constant' if graph is None
                                     else str(graph) for graph in one.graphs)
                elif one.kind == 'play':
                    how = f'{one.low!r} to {one.high!r}'
                elif one.kind == 'follow':
                    how = f'{one.lower_graph} to {one.upper_graph}'
                elif one.kind == 'wiring':
                    how = f'identity * {one.factors[0]!r}'
                else:
                    how = (f'{list(one.factors)!r} + {one.constant!r} '
                           f'on {self.nodes[one.slot_key].name}')
                lines.append(f'{one.kind} {ends} {how} [{one.description}]')
        if self.time_drives:
            lines.append('time-drives version=10')
            for identifier, index in self.time_edges.items():
                lines.append(f'time-drive {identifier} edge={index}')
        return '\n'.join(lines)

    ##############################################
    # The arithmetic the tick and the measurement share

    def values_of(self, bank, clock_values=None):
        """The bank, plus every INTERMEDIATE this program computes from
        it: a plain port or a derived coordinate a compiled edge
        determines, recomputed here rather than stored.

        `Run._values`' own body, moved here so the tick and the control
        measurement have ONE implementation of "the bank plus the
        intermediates" rather than two to keep in step. The corpus
        replay is what proves the move changed nothing.
        """
        values = {self.keys[identifier]: value
                  for identifier, value in bank.items()}
        if self.time_drives:
            clock_values = clock_values or {}
            values.update((key, clock_values.get(identifier, 0.0))
                          for identifier, key in self.time_drives.items())
        for edge in self.edges:
            if all(key in self.bank_keys for key in edge.gives):
                # Nothing this edge computes is an intermediate, so its
                # values were computed here and discarded. Skipping it is
                # behaviour-neutral and removes one graph evaluation per
                # law per tick -- and, with the refusal of a jumping law
                # that drives no owned coordinate, it means a jump graph
                # is never evaluated absolutely at all.
                continue
            for key, value in edge.values(values):
                if key not in self.bank_keys:
                    values[key] = value
        return values

    def deltas_of(self, admissions):
        """One displacement per input, zero everywhere else."""
        from .trajectory import Propagation
        deltas = Propagation({key: 0.0 for key in self.nodes},
                             self._path_demand)
        for input_id, delta in admissions.items():
            if delta:
                deltas[self.source_keys[input_id]] = delta
        return deltas

    def response(self, bank, input_id, epsilon):
        """What every banked coordinate moves by when `input_id` alone
        is displaced by `epsilon` at `bank`.

        The tick's own propagation with NO command, no stop, no staging
        and no record: `values_of`, seeded with one displacement, then
        ONE ordered pass over `edge.increments`. A probe on the
        originating worktree measured it against the run itself and the
        two agree BIT FOR BIT with what
        `sim.move(input_id, by=epsilon, duration=0)` commits on a fresh
        simulation.

        Pure arithmetic over the compiled program, off the tree
        entirely, which is what the ratio measurement needs:
        `program_of` asks a LIVE run for its program rather than
        constructing one, because publication must leave a running
        simulation's ownership, bank and ability to advance intact, and
        constructing a `Sim` releases whatever run owns the tree.

        A CHECK edge determines nothing and is skipped; the conflict
        detection and the messages a failed TICK needs stay on
        `Run._pass`, which a measurement does not have and must not
        borrow.
        """
        values = self.values_of(bank)
        deltas = self.deltas_of({input_id: epsilon})
        landings = {}
        for edge in self.edges:
            if edge.kind == 'check':
                continue
            for key, delta in edge.increments(values, deltas,
                                              landings=landings):
                deltas[key] = delta
        return {identifier: deltas[key]
                for identifier, key in self.keys.items()}

    ##############################################
    # Publication

    def published_controls(self, initial):
        """The version 5 document's `controls` table, keyed and ORDERED
        by qualified control name, each entry's fields in a fixed order,
        so republishing an unchanged model is byte-identical.

        `operation_span` is LAST and present only where the compiled
        control carries one, which is what keeps an entry published
        before it existed byte-identical to the one published now.

        `initial` is the REST BANK, the same one `published` takes, and
        the only thing the ratio is measured at.
        """
        table = {}
        for control in self.controls:
            entry = {'kind': control.kind, 'part': list(control.part)}
            if control.kind == 'button':
                entry['instruction'] = control.instruction
            else:
                entry['input'] = control.input
                entry['per_unit'] = self._per_unit(initial, control)
            entry['joint'] = list(control.joint)
            entry['coordinate'] = control.coordinate
            entry['axis'] = [float(component) for component in control.axis]
            entry['origin'] = [float(component)
                               for component in control.origin]
            if control.span is not None:
                entry['operation_span'] = [control.span[0], control.span[1]]
            table[control.name] = entry
        return table

    def _per_unit(self, initial, control):
        """The coordinate units the part moves per DESIGN unit the input
        travels, measured at the rest bank in BOTH directions.

        The displacement is seeded in the BANK's own units -- native,
        which for an integer driver is one whole step, because
        `Driver.native` rounds a design-unit displacement to whole
        native units ONCE and a displacement below half a step is no
        displacement at all -- and divided by what that displacement is
        worth in design units. For the ordinary unscaled driver the two
        are the same number, `2**-20`: a power of two, so the division
        is exact and an affine chain publishes `-36.0` rather than a
        rounded neighbour of it.

        Both directions are read because one number is what a gesture is
        scaled by: a law with a kink at the rest value has two, and a
        drag scaled by the other direction's would be wrong in one
        direction. The window is this module's own `_CONTROL_AGREEMENT`
        and NOT the program's `agreement`: that one is the window inside
        which two increments of ONE movement are called equal, while
        this is a two-sided finite difference over a law that is allowed
        to curve, and `1e-9` would refuse every smooth non-affine law.

        The published number is the FORWARD reading. A mean would be a
        number neither direction produced.
        """
        declaration = dict(self.inputs)[control.input]
        native, design = _control_displacement(declaration)
        forward = self.response(
            initial, control.input, native)[control.coordinate] / design
        backward = self.response(
            initial, control.input, -native)[control.coordinate] / -design
        if forward == 0.0 and backward == 0.0:
            raise ControlError(
                f"the control '{control.name}' moves "
                f"{'.'.join(control.part)} with the input "
                f"'{control.input}', and at the rest bank that part does "
                f"not move with that input at all: displacing "
                f"'{control.input}' moves the coordinate "
                f"'{control.coordinate}' by nothing in either direction. "
                f"Reaching a coordinate through the program is necessary "
                f"and not sufficient -- an input coupled only through a "
                f"law that is disengaged at rest reaches it and moves it "
                f"not at all -- so there is no scale for the gesture.")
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

    def published(self, initial):
        """The projection a version 5 document carries: what COMPILE
        TIME decided about this machine, and nothing the tick computes.

        `initial` is the REST BANK -- `dict(sim.initial.bank)` -- the one
        number a consumer cannot compute, because computing it means
        running the CAD tree's rest render.

        Every expression slot holds a native graph rather than text: the
        document's own binding pass compiles them together with the
        tree's, so a subexpression a law shares with its own plan's level
        quantity is published once and nothing carries producer-local
        `let(...)` syntax. Branch placeholders are minted HERE, across
        the whole document -- `_j0`, `_j1`, ... in edge order and then
        the graph's postorder -- because the compiler names them per plan
        and three plans calling their first jump `$j0` would let the
        binding pass share one subtree between three different jump
        nodes.
        """
        self._refuse_unqualified()
        names = self.published_names()
        placeholders = self._placeholders(names)
        document = {
            'identity': self.identity,
            'clock': CLOCK_NAME,
            'coordinates': self._published_coordinates(initial),
            'intermediates': sorted(
                node.name for node in self.nodes.values()
                if node.kind == 'intermediate'),
            'edges': [self._published_edge(edge, placeholders[index])
                      for index, edge in enumerate(self.listed())],
            'spans': {identifier: {'low': _published_bound(low, self.profile_indices),
                                   'high': _published_bound(high, self.profile_indices)}
                      for identifier, low, high, _unit in self.spans},
            'sources': {self.nodes[key].name: sorted(names)
                        for key, names in sorted(
                            self.sources.items(),
                            key=lambda item: self.nodes[item[0]].name)
                        if self.nodes[key].kind != 'clock'},
            'limits': {
                'crossing_tolerance': _CROSSING_TOLERANCE,
                'subdivisions': _SUBDIVISIONS,
                'bisection_rounds': _BISECTION_ROUNDS,
                'max_crossings': _MAX_CROSSINGS,
                'agreement': _agreement(),
            },
        }
        if self.profiles:
            document['profiles'] = [profile._published()
                                    for profile in self.profiles]
        if self.time_drives:
            document['time_drives'] = [
                {'id': identifier, 'edge': index}
                for identifier, index in self.time_edges.items()]
        return document

    def published_names(self):
        """Every id the published program's expressions may read: the
        inputs, the bank's coordinates and the intermediates.

        The set a minted name must not collide with, and the set the
        document's binding pass is given so it cannot mint one either.
        """
        found = {identifier for identifier, _declaration in self.inputs}
        found.update(self.coordinates)
        found.update(node.name for node in self.nodes.values())
        return found

    def _refuse_unqualified(self):
        for node in self.nodes.values():
            if node.qualified:
                continue
            raise UnsupportedLaw(
                f"the program names '{node.name}', which is a FALLBACK "
                f'derived from a class name rather than an instance '
                f'path: the node it belongs to is not linked under the '
                f'root, so its qualified id is not computable. A class '
                f'name is not unique across two instances of that class, '
                f'and publishing it would put two different coordinates '
                f'under one name in one expression scope. Hold the node '
                f'on its own attribute of its parent.')

    def _published_coordinates(self, initial):
        entries = {}
        for identifier, _declaration in self.inputs:
            entries[identifier] = {
                'kind': 'input',
                'initial': initial[identifier],
                # A driver declares no DOMAIN -- see the export spec --
                # so there is none to publish and none is invented.
                'domain': None,
            }
        for identifier in self.coordinates:
            unit, domain = self.declared.get(identifier, (None, None))
            entries[identifier] = {
                'kind': 'coordinate',
                'initial': initial[identifier],
                'unit': unit,
                'domain': domain,
            }
        return entries

    def _placeholders(self, names):
        """One `{compiler name: published name}` map per edge, in edge
        order and then the graph's postorder, under a prefix lengthened
        while any published id matches `<prefix>` followed by digits."""
        prefix = _placeholder_prefix(names)
        minted = 0
        found = []
        for edge in self.listed():
            per_edge = []
            plans = ((edge.lower_path.plans[0] if edge.lower_path.plans
                      else None,
                      edge.upper_path.plans[0] if edge.upper_path.plans
                      else None) if edge.kind == 'follow' else
                     tuple(edge.plans[index] if edge.plans else None
                           for index in range(len(edge.gives))))
            for plan in plans:
                mapping = {}
                if plan is not None:
                    for jump in plan.jumps:
                        mapping[jump.placeholder] = f'{prefix}{minted}'
                        minted += 1
                per_edge.append(mapping)
            found.append(per_edge)
        return found

    def _published_edge(self, edge, placeholders):
        entry = {
            'kind': edge.kind,
            'needs': [self.nodes[key].name for key in edge.needs],
            'gives': [self.nodes[key].name for key in edge.gives],
            'description': edge.description,
            'stated_by': edge.stated_by,
        }
        if edge.kind == 'law':
            entry['expressions'] = list(edge.graphs)
            entry['affine'] = list(edge.affine)
            entry['plans'] = [
                _published_plan(edge.plans[index] if edge.plans else None,
                                placeholders[index])
                for index in range(len(edge.gives))]
        elif edge.kind == 'play':
            entry['low'] = edge.low
            entry['high'] = edge.high
        elif edge.kind == 'follow':
            entry['lower'] = edge.lower_graph
            entry['upper'] = edge.upper_graph
            entry['lower_plan'] = _published_plan(
                edge.lower_path.plans[0] if edge.lower_path.plans else None,
                placeholders[0])
            entry['upper_plan'] = _published_plan(
                edge.upper_path.plans[0] if edge.upper_path.plans else None,
                placeholders[1])
        elif edge.kind == 'wiring':
            entry['factor'] = edge.factors[0]
        else:
            entry['factors'] = list(edge.factors)
            entry['constant'] = edge.constant
            entry['slot'] = self.nodes[edge.slot_key].name
        return entry

    def __repr__(self):
        return (f'<program of {self.root_class.__name__}: '
                f'{len(self.nodes)} coordinates, {len(self.edges)} edges>')


def _profile_indices_graph(graph, indices):
    """Replace private profile leaves with literal wire-table indices."""
    root = as_node(graph)
    rewritten = {}
    for node in postorder([root]):
        if node.kind == 'profile':
            rewritten[node] = ExpressionNode(
                'num', text=str(indices[node.value._content_bytes()]))
        elif node.children:
            children = tuple(rewritten.get(child, child) for child in node.children)
            if children != node.children:
                rewritten[node] = ExpressionNode(node.kind, node.op,
                                                 children, node.text)
    return GraphValue(rewritten.get(root, root))


def _written(bound, profile_indices=None):
    """One bound as the identity prints it."""
    if bound is None:
        return 'unbounded'
    if isinstance(bound, GraphValue):
        if profile_indices and any(item.kind == 'profile' for item in
                                   postorder([as_node(bound)])):
            return str(_profile_indices_graph(bound, profile_indices))
        return str(bound)
    return repr(bound)


def _reaching_inputs(nodes, edges, time_drives=None):
    """Every admission source that reaches each node key: the
    CANDIDATE table a stop's group is filtered out of.

    One pass over the already topologically ordered edges, so it costs
    the program once and nothing per tick. A CHECK edge determines
    nothing and contributes nothing. Being reached is necessary and not
    sufficient: whether a candidate actually PUSHES a stopped coordinate
    is a property of the tick, tested there, because an input coupled
    only through a disengaged law reaches it and moves it not at all.
    """
    found = {key: (frozenset({key[1]}) if node.kind == 'input'
                   else frozenset())
             for key, node in nodes.items()}
    for identifier, key in (time_drives or {}).items():
        found[key] = frozenset({identifier})
    for edge in edges:
        if edge.kind == 'check':
            continue
        reached = frozenset().union(*(found[key] for key in edge.needs)) \
            if edge.needs else frozenset()
        for key in edge.gives:
            found[key] |= reached
    return found


class _Node:
    """One coordinate the program computes over: a bank id, or an
    INTERMEDIATE a compiled edge determines.

    `_register` mints one of these for every end of every CANDIDATE
    edge, before `_reaching_the_bank` has decided which candidates the
    program keeps -- it cannot know in advance which ends will turn out
    to belong to a relation left to the ordinary enumeration.
    `compile_program` is what makes the class docstring's "or an
    INTERMEDIATE a compiled edge determines" true of `Program.nodes`:
    it drops the ends of every candidate that did not survive.

    `qualified` is whether `name` is the instance-qualified id or the
    `<ClassName>.<name>` FALLBACK `_qualified` takes when the node is not
    linked under the root. The fallback is good enough for a message and
    is not unique across two instances of one class, so publication
    refuses it rather than putting two coordinates under one name in one
    expression scope.
    """

    __slots__ = ('key', 'name', 'kind', 'qualified')

    def __init__(self, key, name, kind, qualified=True):
        self.key = key
        self.name = name
        self.kind = kind
        self.qualified = qualified

    def __repr__(self):
        return f'<{self.kind} {self.name}>'


##############################################
# Compiling


def compile_program(root, inputs, coordinates, controls=None,
                    instructions=None):
    """The program of `root`, read off what the REST RENDER solved.

    `inputs` is `{qualified id: Driver}` and `coordinates` is
    `{qualified id: (node, name)}`; together they are the bank.

    `controls` and `instructions` are the enumerations `Sim` already
    holds -- `{qualified name: (node, path, declaration)}` each. The
    controls are compiled to the coordinate, joint, axis and origin they
    name, AFTER the program exists, because a `Turn`'s admission is
    checked against `sources`, which the program computes. Nothing about
    the program itself changes: `described()` and therefore `identity`
    never learn that a control exists.
    """
    nodes = {}
    for identifier, _declaration in inputs.items():
        nodes[('input', identifier)] = _Node(
            ('input', identifier), identifier, 'input')
    bank_keys = set(nodes)
    for identifier, (node, name) in coordinates.items():
        from machinome.motion.ports import get_coordinate

        slot = get_coordinate(node, name)
        key = ('slot', id(slot))
        nodes[key] = _Node(key, identifier, 'bank')
        bank_keys.add(key)

    candidates = []
    marked = set()
    for assembly, path, records, formulas, wirings in _units(root):
        for record in records:
            edge = _relation_edge(root, assembly, record, nodes, bank_keys)
            if edge is not None:
                candidates.append(edge)
                if record.block_member:
                    marked.update(edge.gives)
        for wiring in wirings:
            edge = _wiring_edge(root, assembly, wiring, nodes)
            if edge is not None:
                candidates.append(edge)
        for formula in formulas:
            edge = _formula_edge(root, assembly, formula, nodes)
            if edge is not None:
                candidates.append(edge)

    kept = _reaching_the_bank(candidates, bank_keys)
    # `_register` made a node for every end of every CANDIDATE, before
    # `_reaching_the_bank` decided which ones survive -- it cannot know
    # a candidate will be dropped until the walk above has run. A
    # coordinate no kept edge reads or gives is not part of the
    # program: its relation is left to the ordinary enumeration, and
    # the table the rest of `Program` reads as "what this program
    # computes" must not go on carrying it.
    touched = set(bank_keys)
    for edge in kept:
        touched.update(edge.needs)
        touched.update(edge.gives)
    nodes = {key: node for key, node in nodes.items() if key in touched}
    _refuse_opaque(kept, bank_keys, nodes)
    _validate_play_graph(kept, nodes)
    grouped, blocks = _blocked(kept, nodes, bank_keys)
    _agree_on_membership(marked, blocks, nodes)
    ordered = _ordered(grouped, nodes)
    spans, bound_reads = _compiled_spans(root, inputs, coordinates)
    program = Program(root, sorted(inputs.items()), sorted(coordinates),
                      nodes, ordered, spans,
                      _declared_coordinates(coordinates), bound_reads)
    _validate_follow_graph(program)
    if controls:
        program.controls = _compiled_controls(
            root, program, coordinates, controls, instructions or {})
    return program


def _validate_play_graph(edges, nodes):
    """Admit only unbranched play chains rooted directly at an input."""
    play = [edge for edge in edges if edge.kind == 'play']
    if not play:
        return
    writers = {}
    for edge in edges:
        for key in edge.gives:
            writers.setdefault(key, []).append(edge)
    sourced = {}
    for edge in play:
        retained_writers = writers.get(edge.gives[0], ())
        if len(retained_writers) != 1:
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: its '
                f'retained coordinate {nodes[edge.gives[0]].name} has '
                f'{len(retained_writers)} writers. A Play coordinate has '
                f'exactly one writer; an ambiguous writer is refused by '
                f'relation identity.')
        source = edge.needs[0]
        sourced.setdefault(source, []).append(edge)
        if source[0] == 'input':
            continue
        incoming = writers.get(source, ())
        if len(incoming) != 1 or incoming[0].kind != 'play':
            origin = nodes[source].name
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: its play '
                f'source {origin} is not a run-owned driver or the unique '
                f'output of another play relation. Ordinary laws, wirings, '
                f'formulas, and ambiguous writers can reverse within a '
                f'tick and are refused by relation identity.')
    for source, outgoing in sourced.items():
        if len(outgoing) > 1:
            raise UnsupportedLaw(
                f'{nodes[source].name} sources more than one play relation '
                f'({", ".join(edge.description for edge in outgoing)}). '
                f'Play edges form a linear driver-rooted chain; fan-out is '
                f'refused by relation identity.')


def _validate_follow_graph(program):
    """Follow only certified affine sources and the same two physical Bounds."""
    following = [edge for edge in program.edges if edge.kind == 'follow']
    if not following:
        return
    writers = {}
    for edge in program.edges:
        for key in edge.gives:
            writers.setdefault(key, []).append(edge)

    def affine_source(key, seen):
        if key in seen:
            return False
        node = program.nodes[key]
        if node.kind == 'input':
            return True
        incoming = writers.get(key, ())
        if not incoming:
            return node.kind == 'bank'
        if len(incoming) != 1:
            return False
        edge = incoming[0]
        if (edge.kind != 'law'
                or len(edge.gives) != 1 or edge.plans
                or edge.shapes[0] not in ('constant', 'affine')
                or edge.retained):
            return False
        return all(affine_source(need, seen | {key})
                   for need in edge.needs)

    for edge in following:
        own = edge.gives[0]
        name = program.nodes[own].name
        if len(writers.get(own, ())) != 1:
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: Follow '
                f'retained coordinate {name} must have one writer.')
        if any(another is not edge and own in another.needs
               for another in program.edges):
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: Follow '
                f'retained coordinate {name} must be terminal; a downstream '
                f'edge would need its swept path, not its endpoint delta.')
        if not all(affine_source(key, set()) for key in edge.needs[:2]):
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: Follow '
                f'sources must have unbranched affine laws rooted in '
                f'run inputs or held banked coordinates; a wiring or '
                f'formula endpoint chord is not a certified source path.')
        for side, graph in (('low', edge.lower_graph),
                            ('high', edge.upper_graph)):
            bound = program.constraints.get((name, side))
            used = free_names(as_node(graph))
            if (bound is None or set(bound.reads) != used
                    or str(bound.graph) != str(graph)):
                raise UnsupportedLaw(
                    f'{edge.description}, stated by {edge.stated_by}: '
                    f'Follow {side} envelope must have a structurally '
                    f'matching dynamic {side} Bound with exactly its '
                    f'used source reads.')


def _register(nodes, root, end, clock_key=None):
    """`end`'s program node, created on first sight."""
    name, qualified = _qualified(root, end)
    if isinstance(end.ref, ClockRef):
        if end.node is not root:
            raise UnsupportedLaw(
                f'{end.described()}: a time drive must name the running '
                f"root's own clock, not a child or foreign clock.")
        if clock_key is None:
            raise UnsupportedLaw('A running clock is only a relation source.')
        found = nodes.get(clock_key)
        if found is None:
            found = nodes[clock_key] = _Node(clock_key, CLOCK_NAME, 'clock')
        return found
    if end.is_driver:
        key = ('input', name)
    else:
        key = ('slot', id(end.slot))
    found = nodes.get(key)
    if found is None:
        found = nodes[key] = _Node(key, name, 'intermediate', qualified)
    return found


def _relation_edge(root, assembly, record, nodes, bank_keys):
    """One relation as an edge, in the direction the rest render solved
    it -- or `None` when the rest render left it to no one."""
    if record.direction not in ('forward', 'backward'):
        return None
    if record.direction == 'forward':
        sources, targets = record.driver_ends, record.driven_ends
    else:
        sources, targets = record.driven_ends, record.driver_ends
    source_nodes = [_register(nodes, root, end, ('clock', id(record)))
                    for end in sources]
    target_nodes = [_register(nodes, root, end) for end in targets]

    if getattr(record.law, '_machinome_follow', False):
        valid = (record.direction == 'forward'
                 and len(source_nodes) == 3
                 and len(target_nodes) == 1
                 and source_nodes[2].key == target_nodes[0].key
                 and target_nodes[0].key in bank_keys
                 and len({node.key for node in source_nodes}) == 3)
        if not valid:
            raise UnsupportedLaw(
                f'{record.described()}, stated by {type(assembly).__name__}: '
                f'Follow requires two distinct scalar sources followed by '
                f'one banked scalar retained coordinate, with that same '
                f'coordinate driven.')
        names = [node.name for node in source_nodes[:2]]
        tokens = [symbol(name) for name in names]

        def boundary(function, side):
            def refuse(detail):
                raise UnsupportedLaw(
                    f'{record.described()}, stated by '
                    f'{type(assembly).__name__}: Follow {side} envelope '
                    f'{detail}')
            try:
                expression = function(*tokens)
            except Exception as failure:
                refuse(f'cannot be applied to source symbols '
                       f'({type(failure).__name__}: {failure}).')
            graph, plan = _graph_of(expression, refuse)
            if graph is None:
                refuse('must be an expression over its declared sources, '
                       'not a constant; use a held source coordinate.')
            if not free_names(as_node(graph)) <= set(names):
                refuse('reads an undeclared coordinate.')
            path = Edge('law', [node.key for node in source_nodes[:2]],
                        [('follow-boundary', id(graph))],
                        f'{record.described()} {side} boundary',
                        type(assembly).__name__, graphs=(graph,),
                        plans=(plan,) if plan is not None else (),
                        driven=(target_nodes[0].name,), names=names)
            return graph, path

        lower_graph, lower_path = boundary(record.law.lower, 'lower')
        upper_graph, upper_path = boundary(record.law.upper, 'upper')
        return Edge('follow', [node.key for node in source_nodes],
                    [target_nodes[0].key], record.described(),
                    type(assembly).__name__,
                    driven=[target_nodes[0].name],
                    names=[node.name for node in source_nodes],
                    lower_graph=lower_graph, upper_graph=upper_graph,
                    lower_path=lower_path, upper_path=upper_path)

    if getattr(record.law, '_machinome_play', False):
        valid = (record.direction == 'forward'
                 and len(source_nodes) == 2
                 and len(target_nodes) == 1
                 and source_nodes[1].key == target_nodes[0].key
                 and target_nodes[0].key in bank_keys)
        if not valid:
            raise UnsupportedLaw(
                f'{record.described()}, stated by {type(assembly).__name__}: '
                f'Play requires exactly the running shape '
                f'(source & retained).drives(retained, law=Play(...)), '
                f'with one banked scalar retained coordinate named second.')
        return Edge('play', [node.key for node in source_nodes],
                    [target_nodes[0].key], record.described(),
                    type(assembly).__name__, driven=[target_nodes[0].name],
                    names=[node.name for node in source_nodes],
                    low=record.law.low, high=record.law.high)

    banked = [node.key in bank_keys for node in target_nodes]
    if any(banked) and not all(banked):
        raise UnsupportedLaw(
            f'{record.described()}, stated by {type(assembly).__name__}: '
            f'its driven ends are '
            f'{", ".join(node.name for node in target_nodes)}, of which the '
            f'running simulation owns only some. A relation drives one '
            f'group; state the rest as joints, or as a relation of their '
            f'own.')

    # WHICH end a relation reads is decided ONCE, at class definition, by
    # declaration identity (`_self_read_index`), and recorded on the
    # relation: the rest rule and the non-running refusal both key on
    # that answer, and only that check refuses a driven GROUP. Reading it
    # back off the record here rather than re-deriving it from the
    # resolved slots keeps ONE definition of the self-read; what remains
    # is the consistency check between the two, kept as a BACKSTOP for
    # the invariant rather than as a path a running machine takes -- a
    # coordinate spelled two ways disagrees about the read, and the rest
    # render refuses that shape before the compile is reached.
    self_read = record.relation.self_read
    if self_read is None:
        read = []
        agrees = not any(source.key == node.key
                         for node in target_nodes
                         for source in source_nodes)
    else:
        read = [0]
        agrees = (record.direction == 'forward'
                  and len(target_nodes) == 1
                  and self_read < len(source_nodes)
                  and source_nodes[self_read].key == target_nodes[0].key)
    if not agrees:
        raise UnsupportedLaw(
            f'{record.described()}, stated by {type(assembly).__name__}: '
            f'the coordinate it drives is named TWO WAYS -- the child '
            f'standing for its one joint on one side and the coordinate '
            f'on the other -- so the class definition and the resolved '
            f'slots disagree about whether the law reads the end it '
            f'drives. Spell that coordinate the same way on both sides of '
            f'the relation.')
    for index in read:
        if not banked[index]:
            # A retained value is a HISTORY, and an intermediate keeps
            # none: the ordinary enumeration recomputes it absolutely
            # from the bank on every tick, so there is nothing for the
            # law to read back.
            raise UnsupportedLaw(
                f'{record.described()}, stated by {type(assembly).__name__}: '
                f'it reads {target_nodes[index].name}, the end it drives, '
                f'which the running simulation does not own. A retained '
                f'value is a history and only a coordinate the run owns '
                f'keeps one -- a plain port and a derived coordinate are '
                f'calculations the ordinary enumeration recomputes from the '
                f'bank on every tick. State the relation into the joint '
                f'coordinate and let the port follow it.')

    compiled = _law_graphs(assembly, record, source_nodes,
                           len(target_nodes))
    for index in read:
        graph, plan = compiled[index]
        skeleton = plan.skeleton if plan is not None else graph
        own = target_nodes[index].name
        if skeleton is not None and own in free_names(as_node(skeleton)):
            # The SKELETON is the law with every jump node replaced by
            # its branch. A read that survives it enters the law
            # CONTINUOUSLY, which makes the relation a differential
            # equation that the difference of two evaluations does not
            # define.
            raise UnsupportedLaw(
                f'{record.described()}, stated by {type(assembly).__name__}: '
                f'its law reads {own}, the coordinate it drives, '
                f'CONTINUOUSLY -- with every jump node replaced by its '
                f'branch the expression still names it, so the relation is '
                f'a differential equation rather than an increment, and '
                f'f(end) - f(start) does not define one. A read must pass '
                f'through a node that is PIECEWISE CONSTANT in it: floor, '
                f'ceil, sign or a comparison. A remainder alone is not one, '
                f'because a fixed quotient leaves a - q*b, which still '
                f'carries the coordinate\'s slope.')
    graphs = [graph for graph, _plan in compiled]
    plans = [plan for _graph, plan in compiled]
    if any(plan is not None for plan in plans) and not any(banked):
        # A subtracted jump implies a HISTORY, and an intermediate keeps
        # none: the ordinary enumeration recomputes it absolutely from
        # the bank on every tick, so its value would snap by the
        # accumulated jumps while the joint behind it moved smoothly.
        raise UnsupportedLaw(
            f'{record.described()}, stated by {type(assembly).__name__}: '
            f'its law contains a jump and its driven ends are '
            f'{", ".join(node.name for node in target_nodes)}, none of '
            f'which the running simulation owns. A subtracted jump implies '
            f'a history, and only a coordinate the run owns keeps one -- a '
            f'plain port and a derived coordinate are calculations the '
            f'ordinary enumeration recomputes from the bank on every tick, '
            f'so this one would snap while the joint behind it moved '
            f'smoothly. State the relation into the joint coordinate and '
            f'let the port follow it.')
    return Edge('law', [node.key for node in source_nodes],
                [node.key for node in target_nodes],
                record.described(), type(assembly).__name__,
                graphs=graphs,
                plans=plans if any(plan is not None for plan in plans) else (),
                driven=[node.name for node in target_nodes],
                names=[node.name for node in source_nodes])


def _law_graphs(assembly, record, source_nodes, count):
    """The law applied ONCE to a symbolic token per source, checked to be
    an expression the run can evaluate, and compiled into a jump plan
    where it jumps: one `(graph, plan)` per driven end."""
    def refuse(detail):
        raise UnsupportedLaw(
            f'{record.described()}, stated by {type(assembly).__name__}: '
            f'{detail}')

    tokens = [symbol(node.name) for node in source_nodes]
    try:
        if record.direction == 'backward':
            returned = record.law.inverse(tokens[0])
        else:
            returned = record.law.forward(*tokens)
    except Exception as failure:
        refuse(f'the law {record.law!r} cannot be applied to symbols '
               f'({type(failure).__name__}: {failure}). A running law is '
               f'an expression over its sources: it is applied once, to a '
               f'token per source, and the graph it builds is what the run '
               f'integrates. Write it with machinome.math, whose '
               f'primitives are symbolic.')

    if count == 1:
        returned = (returned,)
    else:
        try:
            length = len(returned)
        except TypeError:
            length = None
        if length != count:
            refuse(f'the law {record.law!r} returned {returned!r} for '
                   f'{count} driven ends, which is not a sequence of '
                   f'exactly {count} values.')
    allowed = {node.name for node in source_nodes}
    for value in returned:
        node = symbolic(value)
        if node is not None:
            unknown = free_names(node) - allowed
            if unknown:
                repair = (
                    ' Name the root\'s time declaration explicitly: '
                    '(time & other_sources).drives(target, law=...).'
                    if unknown & {'$t', CLOCK_NAME} else '')
                refuse(f'its expression reads undeclared sources '
                       f'{", ".join(sorted(unknown))}; a running law is '
                       f'an expression over its declared sources.{repair}')
    return [_graph_of(value, refuse) for value in returned]


def _graph_of(value, refuse):
    """`value` as the expression graph the run evaluates and the JUMP
    PLAN beside it, `(None, None)` for a constant, or the refusal naming
    what it is instead."""
    if isinstance(value, bool):
        refuse(f'the law returned {value!r}, which is neither a number nor '
               f'an expression.')
    if isinstance(value, (int, float)):
        return None, None
    if symbolic(value) is None:
        refuse(f'the law returned {value!r}, which is neither a number nor '
               f'an expression over its sources.')
    root, jumps = checked_expression(value, refuse)
    if not jumps:
        return GraphValue(root), None
    _refuse_a_jump_in_a_side(root, jumps, refuse)
    if _only_jumps(root):
        refuse('its expression can move its driven coordinate only by '
               'jumping: with every jump node and the whole argument '
               'subtree beneath it replaced by a constant, no free '
               'coordinate is left. Every jump is subtracted -- a jump '
               'never moves a part -- so this law can never move anything '
               'at all. It states arithmetic, not a mechanism: give the '
               'coordinate a relation that carries slope, or leave the '
               'count to the code that reads the machine.')
    return GraphValue(root), _plan_of(root, jumps)


def _only_jumps(root):
    """Whether the law's CONTINUOUS SKELETON -- every jump node reduced
    to what a FIXED BRANCH leaves of it -- has no free coordinate left.

    `floor(turns)` reduces to a constant and is refused;
    `9 * enabled + floor(turns)` keeps `enabled` and is not, because
    `enabled` still carries slope.

    Four of the five primitives reduce to a constant, so the node and
    the whole argument subtree beneath it go. `%` does not: its branch
    is the integer QUOTIENT, and with that fixed `a % b` reads
    `a - q * b`, which still carries `a`'s slope. Reducing it to a
    constant would refuse `angle % 360` -- the tooth window written with
    the operator instead of the `floor`, which design.md section 6
    requires to read the same at every tick as the `floor` spelling
    does, and which moves by far more than jumping.
    """
    constant = ExpressionNode('num', text='0')
    replaced = {}
    for node in postorder([root]):
        if _is_jump(node):
            if node.op == '%':
                left = replaced.get(node.children[0], node.children[0])
                right = replaced.get(node.children[1], node.children[1])
                replaced[node] = ExpressionNode('binop', '-', (
                    left, ExpressionNode('binop', '*', (constant, right))))
            else:
                replaced[node] = constant
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(
                    node.kind, node.op, children, node.text)
    return not free_names(replaced.get(root, root))


def _wiring_edge(root, assembly, wiring, nodes):
    """A wiring as the forward-only identity edge it already is."""
    source = _slot_node(nodes, root, wiring.slot)
    target = _slot_node(nodes, root, wiring.target)
    factor = 1.0 if wiring.target.scale is None else wiring.target.scale
    return Edge('wiring', [source.key], [target.key],
                wiring.described(), type(assembly).__name__,
                factors=[factor], names=[source.name])


def _slot_node(nodes, root, slot):
    key = ('slot', id(slot))
    found = nodes.get(key)
    if found is None:
        from machinome.node.qualified import DriverIdError

        try:
            name = driver_id(instance_path(slot.node, root), slot.name)
            qualified = True
        except DriverIdError:
            name = f'{type(slot.node).__name__}.{slot.name}'
            qualified = False
        found = nodes[key] = _Node(key, name, 'intermediate', qualified)
    return found


def _formula_edge(root, assembly, formula, nodes):
    """A derived coordinate as the LINEAR edge it is, in the direction
    the rest render resolved it -- or as a CHECK when its slot and every
    term were bound by others, which is the one place two inputs
    prescribing one rigid group can be caught."""
    slot = formula.slot_of(assembly)
    slot_node = _slot_node(nodes, root, slot)
    terms = formula.resolved_terms(assembly)
    term_nodes = [(_register(nodes, root, end), float(coefficient))
                  for end, coefficient in terms]
    constant = float(formula.resolved_constant(assembly))
    described = f"the derived coordinate '{formula.described()}' " \
                f'({formula.written})'

    if slot.binder is formula:
        return Edge('formula', [node.key for node, _ in term_nodes],
                    [slot_node.key], described, type(assembly).__name__,
                    factors=[factor for _, factor in term_nodes],
                    constant=constant, slot_key=slot_node.key)
    for (node, _factor), (end, _coefficient) in zip(term_nodes, terms):
        if end.slot is not None and end.slot.binder is formula:
            needs = [slot_node.key] + [other.key for other, _ in term_nodes
                                       if other is not node]
            factors = ([0.0] + [factor for other, factor in term_nodes
                                if other is not node])
            # The solved-for term's own coefficient travels with it, so
            # `_linear` can divide by it.
            needs.append(node.key)
            factors.append(next(factor for other, factor in term_nodes
                                if other is node))
            return Edge('formula', needs, [node.key], described,
                        type(assembly).__name__, factors=factors,
                        constant=constant, slot_key=slot_node.key)
    needs = [slot_node.key] + [node.key for node, _ in term_nodes]
    factors = [0.0] + [factor for _, factor in term_nodes]
    return Edge('check', needs, (), described, type(assembly).__name__,
                factors=factors, constant=constant, slot_key=slot_node.key)


def _reaching_the_bank(candidates, bank_keys):
    """The edges that matter: one determining a coordinate the run owns,
    one determining anything such an edge reads, and a CHECK over what
    those produce.

    A relation or wiring whose driven ends are all outside the bank and
    reach no bank coordinate -- a pulley driving a belt's plain port --
    is left to the ordinary enumeration, which recomputes it from the
    run-bound sources on every tick.
    """
    matters = set(bank_keys)
    kept = []
    changed = True
    while changed:
        changed = False
        for edge in candidates:
            if edge in kept:
                continue
            reached = (set(edge.needs) if edge.kind == 'check'
                       else set(edge.gives))
            if not (reached & matters):
                continue
            kept.append(edge)
            matters.update(edge.needs)
            matters.update(edge.gives)
            changed = True
    return kept


def _agree_on_membership(marked, blocks, nodes):
    """The PRE-PASS's membership and the COMPILE's, asserted equal.

    They agree BY CONSTRUCTION and not by luck: the pre-pass keeps only a
    cycle holding a BANKED driven end, `_reaching_the_bank` drops a
    candidate only when NO driven end reaches the bank, and a block whose
    gives hold an intermediate is refused above. The assertion is here
    because a disagreement would be an internal error rather than a
    model's mistake, and it names both sides.
    """
    compiled = {key for block in blocks for key in block.gives}
    if marked == compiled:
        return
    def listed(keys):
        return ', '.join(sorted(nodes[key].name for key in keys
                                if key in nodes)) or 'none'
    raise MembershipInvariantError(
        f'the construction pre-pass marked the relations determining '
        f'{listed(marked)} as members of a block and the compile found '
        f'{listed(compiled)}. The two readings of one tree must agree: the '
        f'pre-pass decides what binds nothing at rest and the compile '
        f'decides what is ordered per piece. Construction refused the '
        f'model.')


def _refuse_opaque(kept, bank_keys, nodes):
    """An edge reading a coordinate the run does not own and no kept edge
    computes is refused by name: a plain port the author's `simulate()`
    binds is a value stated imperatively, not a relation the run can
    integrate."""
    computed = {key for edge in kept for key in edge.gives}
    for edge in kept:
        for key in edge.needs:
            if key in bank_keys or key in computed or nodes[key].kind == 'clock':
                continue
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: it is '
                f'sourced from {nodes[key].name}, which the running '
                f'simulation does not own and no relation computes -- a '
                f'plain port an author\'s simulate() binds. The run '
                f'integrates relations over drivers and joint '
                f'coordinates, so state that value as a relation, or give '
                f'the part a joint.')


def _components(kept):
    """The strongly connected components of the program's DEPENDENCY
    GRAPH, in the candidates' own order: edge A precedes edge B when B
    reads a coordinate A determines, with a coordinate an edge itself
    determines EXCLUDED (that is the self-read, which is not a wait on
    anything else).

    Tarjan, iterative so a deep chain cannot exhaust the interpreter's
    stack, and with every adjacency list kept in the candidates' order so
    the components and their members come out the same for a given tree
    on every run and in every process.
    """
    determiner = {}
    for index, edge in enumerate(kept):
        for key in edge.gives:
            determiner[key] = index
    after = []
    for edge in kept:
        found = []
        for key in edge.needs:
            if key in edge.gives:
                continue
            source = determiner.get(key)
            if source is not None and source not in found:
                found.append(source)
        after.append(found)
    return _strongly_connected(after)


def _blocked(kept, nodes, bank_keys):
    """`kept` with every nontrivial strongly connected component
    contracted to ONE compound `block` edge, or the refusal that names
    what cannot be one.

    The program is acyclic again afterwards, which is what keeps every
    order, every document and every tick of a program with NO block
    exactly what it was.
    """
    components = _components(kept)
    blocks = []
    contracted = []
    taken = set()
    for component in components:
        if len(component) < 2:
            continue
        members = [kept[index] for index in component]
        _refuse_unselectable(members, bank_keys, nodes)
        block = _Block(members, nodes)
        stuck = block.unconditional_cycle()
        if stuck:
            raise UnsupportedLaw(_cycle_message(stuck))
        blocks.append((component[0], block))
        taken.update(component)
    if not blocks:
        return list(kept), ()
    made = {position: _block_edge(block) for position, block in blocks}
    for index, edge in enumerate(kept):
        if index in made:
            contracted.append(made[index])
        elif index not in taken:
            contracted.append(edge)
    return contracted, tuple(block for _position, block in blocks)


def _block_edge(block):
    """One block as the single `Edge` the program carries."""
    needs = []
    for member in block.members:
        for key in member.needs:
            if key not in needs:
                needs.append(key)
    return Edge('block', needs, block.gives,
                '; '.join(member.description for member in block.members),
                ', '.join(dict.fromkeys(member.stated_by
                                        for member in block.members)),
                driven=block.names, block=block)


def _refuse_unselectable(members, bank_keys, nodes):
    """What cannot be a block member, refused by relation identity."""
    for edge in members:
        if edge.kind in ('wiring', 'formula'):
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: it is on a '
                f'dependency cycle -- '
                f'{", ".join(other.description for other in members)} -- and '
                f'it carries no jump node, so no selection can switch what '
                f'it reads. A cycle is admitted only where every dependency '
                f'inside it is gated by a jump node whose level reads no '
                f'coordinate the cycle determines. State the value as a '
                f'relation whose law carries the gate.')
    for edge in members:
        if len(edge.gives) != 1:
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: it drives '
                f'a GROUP and it is on a dependency cycle -- '
                f'{", ".join(other.description for other in members)}. A '
                f'member of a block drives ONE coordinate, because what a '
                f'selection switches is decided per driven end off that '
                f"end's own expression, while a group's ends are claimed "
                f'and bound together. State each end as a relation of its '
                f'own.')
    for edge in members:
        if edge.gives[0] not in bank_keys:
            raise UnsupportedLaw(
                f'{edge.description}, stated by {edge.stated_by}: it drives '
                f'{nodes[edge.gives[0]].name}, which the running simulation '
                f'does not own, and it is on a dependency cycle -- '
                f'{", ".join(other.description for other in members)}. A '
                f'block advances its coordinates PIECE BY PIECE inside a '
                f'tick, and only a coordinate the run owns keeps that '
                f'history -- a plain port and a derived coordinate are '
                f'calculations the ordinary enumeration recomputes from the '
                f'bank on every tick. State the relation into the joint '
                f'coordinate and let the port follow it.')


def _cycle_message(stuck):
    """The refusal a cycle no selection breaks has always had, with one
    sentence saying what a switch would be."""
    return (f'the relations {", ".join(edge.description for edge in stuck)} '
            f'form a cycle the run cannot order: each waits on a coordinate '
            f'another determines. A running program is acyclic, because the '
            f'rest render solved every relation in one direction. A '
            f'dependency inside a cycle is admitted only where it is '
            f'SWITCHED: a source that folding a jump node to zero removes '
            f'from the law, where that node\'s level reads no coordinate '
            f'the cycle determines and its zero branch is one the node holds '
            f'over an INTERVAL of that level -- floor, ceil, a remainder or '
            f'a comparison, and not sign, whose zero is a single point.')


def _ordered(kept, nodes):
    """The edges in an order where every edge's sources are determined
    before it runs: Kahn over the ends each edge determines.

    A coordinate no edge determines is resolved from the start -- it is
    an input, or it HOLDS -- so an edge waits only on the ends something
    else in the program moves. A need an edge itself GIVES is a READ of
    what that coordinate HOLDS, not a wait on something else, so it is
    ignored here: the edge is ready as soon as everything ELSE it reads
    is.
    """
    determiner = {}
    for edge in kept:
        for key in edge.gives:
            determiner[key] = edge
    resolved = {key for key in nodes if key not in determiner}
    order = []
    remaining = list(kept)
    while remaining:
        ready = [edge for edge in remaining
                 if all(key in resolved or key in edge.gives
                        for key in edge.needs)]
        if not ready:
            # Unreachable once every strongly connected component is
            # contracted to one entry, and kept as the backstop for that
            # invariant rather than as a path a machine takes.
            raise UnsupportedLaw(_cycle_message(remaining))
        for edge in ready:
            order.append(edge)
            remaining.remove(edge)
            resolved.update(edge.gives)
    return order

##############################################
# Publication helpers




def _agreement():
    """`run.py`'s `_TOLERANCE`, imported where it is read rather than at
    module scope: `run` imports THIS module."""
    from .run import _TOLERANCE

    return _TOLERANCE


def _published_bound(bound, profile_indices=None):
    if bound is None or isinstance(bound, float):
        return bound
    if profile_indices and any(item.kind == 'profile' for item in
                               postorder([as_node(bound)])):
        bound = _profile_indices_graph(bound, profile_indices)
    return {'expression': bound}


##############################################
# What a producer takes from a running root


def owning_run(root):
    """The `Run` that currently owns `root`'s tree, or None."""
    return getattr(root.__dict__.get('_run_binder'), 'owner', None)


def _block_members(root):
    """Mark every relation record of `root`'s linked tree that lies on a
    dependency CYCLE determining at least one coordinate the run BANKS.

    Run at `Sim` construction, BEFORE the rest render, because the rest
    render is what refuses such a cycle today -- `DoublyBound` where the
    driven ends carry rest guards and `UnreachedCoordinate` where they do
    not -- so a rule only the compile knows cannot save it (design.md
    section 5). The records exist with their ends resolved at that point;
    nothing here renders, binds or poses anything.

    The graph is built over RESOLVED DRIVEN SLOTS from EVERY relation
    record, EVERY wiring and EVERY derived coordinate, each taken FORWARD
    AS DECLARED -- which for a relation of several ends and for a wiring
    is the only direction it has. A wiring and a derived coordinate are
    in the graph so the cycle is SEEN; they carry no mark, because they
    bind nothing this rule could change and the compile is what refuses
    them. An SCC determining NO banked coordinate is left alone: the
    compile drops it before it orders anything, and marking it would make
    a legitimate model bind nothing at rest for a block that is never
    compiled.

    Idempotent: it recomputes membership from the records and rewrites
    every mark, so a second simulation over a shared tree decides afresh.
    """
    from machinome.motion.ports import get_coordinate

    banked = {id(get_coordinate(node, name))
              for _identifier, (node, name)
              in qualified_coordinates(root).items()}
    units = []
    for assembly, _path, records, formulas, wirings in _units(root):
        for record in records:
            record.block_member = False
            units.append((record,
                          [_pre_key(root, end) for end in record.driver_ends],
                          [_pre_key(root, end) for end in record.driven_ends]))
        for wiring in wirings:
            units.append((None, [('slot', id(wiring.slot))],
                          [('slot', id(wiring.target))]))
        for formula in formulas:
            slot = formula.slot_of(assembly)
            units.append((None,
                          [_pre_key(root, end) for end, _coefficient
                           in formula.resolved_terms(assembly)],
                          [('slot', id(slot))]))
    determiner = {}
    for index, (_record, _sources, driven) in enumerate(units):
        for key in driven:
            determiner[key] = index
    after = []
    for _record, sources, driven in units:
        found = []
        for key in sources:
            if key in driven:
                continue
            source = determiner.get(key)
            if source is not None and source not in found:
                found.append(source)
        after.append(found)
    for component in _strongly_connected(after):
        if len(component) < 2:
            continue
        if not any(key[0] == 'input' or key[1] in banked
                   for index in component for key in units[index][2]):
            continue
        for index in component:
            record = units[index][0]
            if record is not None:
                record.block_member = True


def _pre_key(root, end):
    """One resolved end as the pre-pass addresses it: an input by its
    qualified id, anything else by its slot's identity."""
    if end.is_driver:
        return ('input', _qualified(root, end)[0])
    return ('slot', id(end.slot))


def _strongly_connected(after):
    """Tarjan over an adjacency list, iteratively, with the components
    and their members in the list's own order."""
    index_of, low, on_stack, stack = {}, {}, set(), []
    counter = [0]
    found = []
    for root in range(len(after)):
        if root in index_of:
            continue
        work = [(root, 0)]
        while work:
            node, step = work[-1]
            if step == 0:
                index_of[node] = low[node] = counter[0]
                counter[0] += 1
                stack.append(node)
                on_stack.add(node)
            if step < len(after[node]):
                work[-1] = (node, step + 1)
                child = after[node][step]
                if child not in index_of:
                    work.append((child, 0))
                elif child in on_stack:
                    low[node] = min(low[node], index_of[child])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index_of[node]:
                component = []
                while True:
                    other = stack.pop()
                    on_stack.discard(other)
                    component.append(other)
                    if other == node:
                        break
                found.append(sorted(component))
    found.sort(key=lambda component: component[0])
    return found


def release_tree(root):
    """Drop a previous run's ownership of `root`'s tree.

    ONE simulation owns a tree at a time and the NEWEST takes it: the
    run's claim on the root and on every joint coordinate it bound is
    dropped, so the rest render that follows finds a tree no run owns and
    poses it exactly as it would a tree no run ever touched. The released
    run refuses to advance afterwards (`Run._owns`), because its bank no
    longer describes the tree.
    """
    from machinome.motion.ports import get_coordinate, run_owned

    root.__dict__.pop('_run_binder', None)
    # The BLOCK MARKS are deliberately NOT dropped here. They are a pure
    # function of the tree's declared relations rather than run state,
    # and `program_of` releases a tree it is about to RE-RENDER for the
    # producer: clearing them would leave a block's relations unmarked
    # for that render, which would then refuse the model `DoublyBound`.
    # What keeps a stale mark harmless is `_step_relation`'s running-root
    # guard -- a marked record is solved, deferred and refused exactly as
    # it is today under any other time base -- and the pre-pass's own
    # idempotence, which rewrites every mark from the records on each
    # running construction.
    for _identifier, (node, name) in qualified_coordinates(root).items():
        slot = get_coordinate(node, name)
        if run_owned(slot):
            slot._value = None
            slot.binder = None
            slot._enum_marker = None


def program_of(root):
    """The compiled program of a running root and its REST BANK, taken
    WITHOUT taking the tree over.

    A live run is the authority on both and is asked for them: it holds
    the program it compiled and the snapshot it took at construction, and
    a publication is a read that must leave no trace on it. With no run,
    one is constructed and released again -- the same construction, so
    the published program and identity are the run's by construction
    rather than by two implementations agreeing -- and every node's
    snapshot is put back and re-rendered, so a caller that held a posed
    tree still holds one.

    A root the run cannot be constructed over has no program to publish,
    and this raises exactly what `Sim` raises.
    """
    run = owning_run(root)
    if run is not None:
        return run.program, dict(run.initial.bank)
    from .sim import Sim

    snapshots = _snapshots(root)
    try:
        sim = Sim(root, 1.0)
        return sim.program, dict(sim.initial.bank)
    finally:
        release_tree(root)
        _restore(snapshots, root)
