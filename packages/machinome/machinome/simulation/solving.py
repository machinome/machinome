# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""What the machine's engine solves and compiles with.

The jump vocabulary and its locator -- a level's shape, its plan, the
solve of an affine stretch, the cut of a kinked one at its own
breakpoints, the far-side landing walked in float ordinal space -- and
the checks an expression passes before anything is located on it; the
publication helpers a document's plans are written with; the tree walks
that read a model's relations, its declared spans and its coordinates;
and the compile of the controls declared on parts.
"""

import math
import operator
import re
import struct
from dataclasses import dataclass

from machinome import math as motion_math
from machinome.expression_graph import (ExpressionNode, GraphValue, as_node,
                                        free_names, postorder, symbol,
                                        symbolic, _HELD_FAILURES, _Held,
                                        _earliest, _holds_a_conditional)
from machinome.math import SYMBOLIC_BUILTINS
from machinome.motion.couplings import (_solved_formulas, _wirings,
                                        CouplingError)
from machinome.motion.joints import coordinates_of, declared_joints
from machinome.node.qualified import driver_id, instance_path, DriverIdError


# The primitives that JUMP, and are therefore recognized and planned for
# rather than integrated straight through. `floor`, `ceil` and `sign`
# jump by construction; `%` jumps at every period; a comparison is a
# step. `wrap()` is built on `ceil` and integrates through this list;
# `piecewise()` is a sum of `clamp01` terms and holds no jump node at
# all.
_JUMP_CALLS = ('floor', 'ceil', 'sign')
_JUMP_OPERATORS = ('%', '<', '<=', '>', '>=', '==', '!=')

# The KINKS: the CONTINUOUS SELECTIONS of `SYMBOLIC_BUILTINS`. Each
# returns ONE OF ITS OPERANDS EXACTLY -- `abs(x)` is `x` or `-x`,
# `min(a, b)` and `max(a, b)` are `a` or `b`, bit for bit -- and is
# continuous where the operands meet, so a quantity built over them is
# PIECEWISE AFFINE wherever its operands are, and its pieces are solved
# rather than searched. They are not jumps: a kink RECORDS NOTHING, and
# its breakpoints only sub-divide a solve (design.md section 4.3).
# `clamp`, `clamp01`, `ramp` and `piecewise` are compositions of these.
_KINK_CALLS = ('abs', 'min', 'max')

# The shapes a followed quantity can have. `'kinked'` is the one this
# cycle adds, and it is INTERNAL: the published `affine` flag stays the
# two-valued statement the export spec defines, so a kinked quantity
# publishes `false`.
_MOVABLE = ('constant', 'affine', 'kinked')
_AFFINE = ('constant', 'affine')

# A comparison's level quantity is `a - b` and its one surface is zero,
# so its branch is the operator read against zero -- exactly what
# `GraphValue.evaluate` computes, whose `bool` arithmetic then reads as
# 1 or 0.
_COMPARISONS = {'<': operator.lt, '<=': operator.le, '>': operator.gt,
                '>=': operator.ge, '==': operator.eq, '!=': operator.ne}

# Three tolerances, and no more (design.md section 5).
#
# `_CROSSING_TOLERANCE` is stated in `t`, the tick's own dimensionless
# fraction, so one number serves a law over several sources with several
# units: it converts to each source's units by multiplying by that
# source's travel over the tick. It is the bisection's stopping bracket
# AND the width below which two crossings are one cut. The run calls two
# increments equal within `1e-9 * max(1, |a|, |b|)`, so a crossing
# located three orders finer than that can never manufacture a
# disagreement, and bisecting further is below the resolution of `t` as a
# double over a tick of unit travel.
#
# There is deliberately NO surface tolerance. The question "is this
# coordinate ON the surface" is never asked: a branch is read at a
# piece's midpoint, which is a point genuinely inside it.
_CROSSING_TOLERANCE = 1e-12

# How finely a level quantity that is NOT affine in the sources is
# sampled before each bracketed crossing is bisected. The search resolves
# any crossing pair separated by more than 1/64 of the tick's travel; a
# level quantity that turns twice inside one sub-interval is outside the
# guarantee, and the answer to that is a smaller dt.
_SUBDIVISIONS = 64

# 40 rounds already reach 2**-40 < 1e-12 from a unit bracket; this is the
# safety net, not the working number.
_BISECTION_ROUNDS = 64

# How far the far-side landing walks out from the segment's own
# arithmetic before it gives up, with the stride DOUBLING from one ulp:
# 200 doublings cover every distance a double can express, so this is the
# safety net and never the working number (a solved crossing is a couple
# of ulps out, a searched one up to `_CROSSING_TOLERANCE` of the piece's
# travel).
_WALK_STRIDES = 200

# The per-graph per-tick bound on the partition. A thousand surfaces in
# one tick is a dt that is not resolving the mechanism, and an unbounded
# partition would be an unbounded per-tick cost inside a mode whose whole
# promise is bounded memory.
_MAX_CROSSINGS = 1000


class UnsupportedLaw(CouplingError):
    """A relation cannot be compiled into the running program, or cannot
    be integrated over a tick: its law is not an expression over its
    sources, is sourced from a coordinate the run does not own and no
    edge computes, can move its coordinate only by jumping, carries a
    jump with nowhere to keep its history, or divides by zero somewhere
    on the tick's own path.

    A declared range's BOUND is compiled by exactly the same rule and
    refused by the same kind: it is applied once to a symbolic token for
    the joint's own coordinate, and what the expression cannot say is
    refused here rather than evaluated wrongly every tick.
    """


class TooManyCrossings(CouplingError):
    """One tick would cut a law's path more times than the run admits.
    The tick committed nothing."""


class LandingInvariantError(RuntimeError):
    """A self-read cut placed the driven coordinate nowhere.

    The landing is bracketed by stepping out from the segment's own
    arithmetic with the stride doubling from one ulp, and `_WALK_STRIDES`
    doublings cover every distance a double can express. A cut exists
    because the level crossed the surface, so the branch differs
    somewhere on either side of it and a bracket is found by
    construction. This is therefore a broken invariant of the run rather
    than a dt that is too coarse -- the `StopInvariantError` it is
    modelled on says the same of a stop -- and it is raised rather than
    committing a value the design says is never committed. The tick
    committed nothing.
    """


def qualified_coordinates(root):
    """Every JOINT COORDINATE in `root`'s linked tree, by qualified id.

    `{qualified_id: (node, name)}`, the id being the instance path
    joined with the name `coordinates_of` reports -- the joint's own for
    a joint owning one, `<joint>.<coordinate>` for each of a `Free`.
    Every linked node the walk reaches is visited, LEAVES INCLUDED,
    because a joint may be declared on a leaf; only an assembly has
    children to descend into, exactly as `drive_tree`'s own walk has it.

    Plain ports and derived coordinates are deliberately absent: they are
    calculations over the state, recomputed by the ordinary enumeration
    on every tick, and the run stores no calculation.
    """
    from machinome.node.assembly import _rest_children

    found = {}

    def visit(node, path):
        for joint in declared_joints(type(node)).values():
            for name in coordinates_of(joint):
                found[driver_id(path, name)] = (node, name)
        if getattr(node, '_states', None) is None:
            return
        for child in _rest_children(node):
            visit(child, path + (child.name,))

    visit(root, ())
    return found


##############################################
# The jump plan


class _Jump:
    """One jump node of a law, as the plan carries it.

    `argument` is the node's LEVEL QUANTITY -- the continuous expression
    whose surfaces it crosses -- with every jump node INSIDE it already
    replaced by its own branch placeholder, so evaluating it on a piece
    where those branches are fixed is one ordinary evaluation.
    `placeholder` is the free name the skeleton reads this node's branch
    under.
    """

    __slots__ = ('primitive', 'placeholder', 'argument', 'shape', 'affine',
                 'kinks')

    def __init__(self, primitive, placeholder, argument, shape):
        self.primitive = primitive
        self.placeholder = placeholder
        self.argument = argument
        # The level quantity's SHAPE, which decides how its crossings are
        # located: solved from a piece's two ends when affine, solved on
        # each sub-interval between its kinks when kinked, sampled
        # otherwise.
        self.shape = shape
        # The TWO-VALUED statement the export spec defines and
        # `_published_plan` carries: a kinked level publishes `False`,
        # because a consumer that has not learned to cut at a kink must
        # go on searching it rather than interpolating THROUGH it.
        self.affine = shape in _AFFINE
        self.kinks = _KinkCuts(argument) if shape == 'kinked' else None

    def __repr__(self):
        return (f'<{self.primitive} jump on {self.argument} '
                f'{self.shape or "searched"}>')


class JumpPlan:
    """How a law that jumps is integrated over one tick.

    The tick moves the law's sources along the straight line from the
    values they hold to those values plus the increments they were
    given, parametrised by `t` in [0, 1] -- in the JOINT source space
    for a law naming several, which is what makes a gate closing while a
    shaft turns one question rather than two.

    That path is cut at every crossing of every jump surface it meets.
    On each open piece every jump node holds one BRANCH, read by
    evaluating its level quantity at the piece's MIDPOINT: a point
    genuinely inside the piece, so the value read there IS the branch,
    exactly, at any magnitude of source and from either direction of
    travel. The law with those branches substituted is continuous on the
    closed piece, so the increment is the plain sum of its change over
    the pieces -- with no epsilon, no one-sided limit rule and no
    direction test anywhere.
    """

    __slots__ = ('skeleton', 'jumps')

    def __init__(self, skeleton, jumps):
        self.skeleton = skeleton
        self.jumps = tuple(jumps)

    def __repr__(self):
        return f'<jump plan of {len(self.jumps)} nodes: {self.skeleton}>'

    ##############################################
    # The increment

    def increment(self, start, delta, described, coordinate,
                  crossings=None, tick=0, forced=None, law_edge=None):
        """The CONTINUOUS part of this law's change over one tick.

        `forced` is the one thing a BLOCK adds: a map from a SELECTOR's
        placeholder to the branch the block read at that piece's
        midpoint. A forced node is a CONSTANT here -- its crossings were
        located by the block over the whole stretch and are not located
        again, and every reading of its branch is the number the block
        substituted -- so the order the block chose and the branch this
        member reads cannot disagree (design.md section 3).
        """
        if not any(delta.values()):
            # A zero-length path contributes zero without evaluating
            # anything -- and must never reach the sum below, where a
            # one-point piece would read as minus a jump.
            return 0.0
        paths = _LevelPaths(_moving_names(delta))
        cuts = self._partition(start, delta, described, coordinate,
                               crossings, tick, forced, paths)
        total = 0.0
        for left, right in zip(cuts, cuts[1:]):
            branches = self._branches(start, delta, (left + right) / 2.0,
                                      len(self.jumps), described, coordinate,
                                      forced, paths)
            total += (self._substituted(start, delta, right, branches,
                                        law_edge, coordinate)
                      - self._substituted(start, delta, left, branches,
                                          law_edge, coordinate))
        return total

    def _substituted(self, start, delta, t, branches, law_edge=None,
                     coordinate=None):
        values = _along(start, delta, t)
        values.update(branches)
        if law_edge is None:
            return self.skeleton.evaluate(values)
        return _law_call(law_edge, coordinate, self.skeleton.evaluate, values)

    def _branches(self, start, delta, t, count, described, coordinate,
                  forced=None, paths=None):
        """Every jump node's branch at one point of the path, in
        postorder, so a node nested inside another's argument is
        determined first.

        A node the caller FORCED reads the branch it was given and its
        level is never evaluated: one of the two places a block's
        selector is read. This is a ONE-SHOT point -- every jump here is
        asked its branch exactly once for this `t` -- so `paths`, when
        given, still shares a jump's decided STRUCTURE with any other use
        of it in the same scope, but always binds.
        """
        values = _along(start, delta, t)
        found = {}
        piece = paths.new_piece() if paths is not None else None
        for jump in self.jumps[:count]:
            if forced is not None and jump.placeholder in forced:
                branch = forced[jump.placeholder]
            elif paths is not None:
                level = paths.value(jump, piece, values, described,
                                    coordinate)
                branch = _branch_of(jump, level)
            else:
                level = self._level(jump, values, described, coordinate)
                branch = _branch_of(jump, level)
            found[jump.placeholder] = branch
            values[jump.placeholder] = branch
        return found

    def _level(self, jump, values, described, coordinate):
        return _leveled(lambda: jump.argument.evaluate(values),
                        jump, described, coordinate)

    ##############################################
    # The partition

    def cuts(self, start, delta, described, coordinate, forced=None):
        """The breakpoints this law's own jumps put on the tick's path.

        The partition the increment already builds, made reachable and
        recording nothing: between two consecutive cuts every jump node
        holds one branch, so a law whose SKELETON is affine has a value
        that is affine in `t` there -- which is what lets a stop on it be
        SOLVED piece by piece rather than searched (design.md section 2,
        case 2).
        """
        if not any(delta.values()):
            return (0.0, 1.0)
        return tuple(self._partition(start, delta, described, coordinate,
                                     None, 0, forced))

    def retained(self, own):
        """This plan read in TWO LAYERS, for a driven end whose own law
        reads it: the jump nodes that do not depend on `own` keep the
        partition below, and the ones that do are walked inside each of
        its pieces (`_Retained`, the running engine's walk)."""
        from .program import _Retained

        return _Retained(self, own)

    def _partition(self, start, delta, described, coordinate,
                   crossings, tick, forced=None, paths=None, closed=False):
        """The tick's path, cut at every crossing of every jump surface.

        The jump nodes are taken in POSTORDER, so a node's level
        quantity is asked where it crosses only once every jump node
        inside it has already cut the path: on each pair of consecutive
        cuts those inner branches are constant, which is what makes the
        level quantity a continuous function of `t` there and the search
        below well-posed.

        `paths` is this call's own level path values (design.md section
        3.3): built here when a caller does not already hold one for a
        wider scope, one per jump, and re-bound every piece on `inner`.
        """
        if paths is None:
            paths = _LevelPaths(_moving_names(delta))
        cuts = [0.0, 1.0]
        located = []
        for index, jump in enumerate(self.jumps):
            if forced is not None and jump.placeholder in forced:
                # The block located this node's crossings over the WHOLE
                # stretch already, and its branch is a constant on this
                # piece: re-locating it here is the second reading this
                # design exists to remove.
                continue
            found = []
            for left, right in zip(cuts, cuts[1:]):
                inner = self._branches(start, delta, (left + right) / 2.0,
                                       index, described, coordinate, forced,
                                       paths)
                piece = paths.new_piece()
                found.extend(self._crossings_of(
                    jump, start, delta, inner, left, right,
                    described, coordinate, paths, piece,
                    closed=closed and right == 1.0))
                if len(found) > _MAX_CROSSINGS:
                    raise _too_many(described, coordinate, jump, len(found))
            if not found:
                continue
            found = _deduplicated(found)
            cuts = _merged(cuts, [where for where, _level in found])
            if len(cuts) - 2 > _MAX_CROSSINGS:
                raise _too_many(described, coordinate, jump, len(cuts) - 2)
            located.extend((where, index, jump.primitive, level)
                           for where, level in found)
        if crossings is not None and located:
            # Sorted by the fraction of the tick, and by the graph's
            # postorder where two coincide, so the listing is
            # deterministic. Only the running engine records them.
            from .program import Crossing

            located.sort(key=lambda entry: (entry[0], entry[1]))
            crossings.extend(
                Crossing(tick, described, coordinate, primitive, level, where)
                for where, _index, primitive, level in located)
        return cuts

    def _crossings_of(self, jump, start, delta, inner, left, right,
                      described, coordinate, paths=None, piece=None,
                      closed=False):
        """Where `jump` reaches one of its surfaces between two cuts."""
        if getattr(delta, 'curved', False):
            return self._searched(jump, start, delta, inner, left, right,
                                  described, coordinate, paths, piece)
        if jump.affine:
            return self._solved(jump, start, delta, inner, left, right,
                                described, coordinate, closed=closed, paths=paths,
                                piece=piece)
        if jump.shape == 'kinked':
            # A KINKED level is affine on each sub-interval between its
            # own kinks, so the piece is cut there -- recording nothing,
            # counting toward nothing -- and each sub-piece is solved.
            # The kink's own LEVEL is a DIFFERENT sub-graph (`_kink_level`
            # builds a fresh `a - b` node for `min`/`max`) and stays on
            # `GraphValue.evaluate` this cycle (design.md section 3.3).
            def at(t):
                values = _along(start, delta, t)
                values.update(inner)
                return values

            breaks = jump.kinks.between(at, left, right)
            if not breaks:
                # No kink is reached inside this piece, so the level IS
                # affine over the whole of it.
                return self._solved(jump, start, delta, inner, left, right,
                                    described, coordinate, closed=closed, paths=paths,
                                    piece=piece)
            edges = (left,) + breaks + (right,)
            found = []
            for index, (low_t, high_t) in enumerate(zip(edges, edges[1:])):
                # The right end is INCLUSIVE for every sub-piece but the
                # last, so a surface lying exactly on an interior
                # breakpoint is not lost between the two sub-pieces that
                # meet there; `_deduplicated` is what stops it being
                # taken twice, and it exists for exactly this. Every
                # sub-piece here still shares ONE `inner` (the SAME
                # branches, and so the SAME piece token): only the
                # kink's own level, left on `GraphValue.evaluate`,
                # distinguishes them.
                found.extend(self._solved(
                    jump, start, delta, inner, low_t, high_t, described,
                    coordinate, closed=closed or index < len(edges) - 2, paths=paths,
                    piece=piece))
            return _deduplicated(found)
        return self._searched(jump, start, delta, inner, left, right,
                              described, coordinate, paths, piece)

    def _solved(self, jump, start, delta, inner, left, right,
                described, coordinate, closed=False, paths=None,
                piece=None):
        """An AFFINE stretch of the level quantity: determined everywhere
        on it by its two endpoint values, so every surface between them
        is SOLVED -- all of them, which is what makes a crank that passes
        three tooth windows in one tick add three throws rather than one.

        `closed` takes the stretch's RIGHT end inclusively, for a
        sub-piece another sub-piece continues from. The LEFT end is
        exclusive either way: at the piece's own left end that surface is
        not one the piece crosses, and at an interior breakpoint it was
        reached by the sub-piece before.
        """
        low = self._level_at(jump, start, delta, left, inner,
                             described, coordinate, paths, piece)
        high = self._level_at(jump, start, delta, right, inner,
                              described, coordinate, paths, piece)
        if high == low:
            return []
        found = []
        for level in _surfaces(jump, low, high, described, coordinate,
                               inclusive=closed):
            if closed and level == low:
                continue
            found.append((left + (right - left)
                          * (level - low) / (high - low), level))
        return found

    def _searched(self, jump, start, delta, inner, left, right,
                  described, coordinate, paths=None, piece=None):
        """Anything else: sampled, bracketed and bisected."""
        width = (right - left) / _SUBDIVISIONS
        points = [left + width * step for step in range(_SUBDIVISIONS)]
        points.append(right)
        levels = [self._level_at(jump, start, delta, where, inner,
                                 described, coordinate, paths, piece)
                 for where in points]
        found = []
        for step in range(_SUBDIVISIONS):
            low, high = levels[step], levels[step + 1]
            for level in _surfaces(jump, low, high, described, coordinate,
                                   inclusive=True):
                if low == level:
                    # A sample that IS on the surface is the crossing;
                    # there is nothing to bisect, and taking it exactly
                    # is what keeps the answer exact when a crossing
                    # falls on a sub-interval boundary.
                    found.append((points[step], level))
                elif high == level:
                    found.append((points[step + 1], level))
                else:
                    found.append((self._bisect(
                        jump, start, delta, inner, level, points[step],
                        points[step + 1], described, coordinate, paths,
                        piece), level))
            if len(found) > _MAX_CROSSINGS:
                break
        return found

    def _bisect(self, jump, start, delta, inner, level, low, high,
                described, coordinate, paths=None, piece=None):
        below = self._level_at(jump, start, delta, low, inner,
                               described, coordinate, paths, piece) - level
        for _round in range(_BISECTION_ROUNDS):
            if high - low <= _CROSSING_TOLERANCE:
                break
            middle = (low + high) / 2.0
            here = self._level_at(jump, start, delta, middle, inner,
                                  described, coordinate, paths, piece) - level
            if here == 0.0 or (here < 0.0) != (below < 0.0):
                high = middle
            else:
                low, below = middle, here
        return (low + high) / 2.0

    def _level_at(self, jump, start, delta, t, inner, described, coordinate,
                  paths=None, piece=None):
        values = _along(start, delta, t)
        values.update(inner)
        if paths is None:
            return self._level(jump, values, described, coordinate)
        return paths.value(jump, piece, values, described, coordinate)


def _is_jump(node):
    return ((node.kind == 'call' and node.op in _JUMP_CALLS)
            or (node.kind == 'binop' and node.op in _JUMP_OPERATORS))


def _along(start, delta, t):
    """The sources at `t` along the tick's straight path.

    At `t == 1` this is exactly `start + delta`, the same float the
    caller computed, because it is the same arithmetic.
    """
    if hasattr(delta, 'along'):
        return delta.along(start, t)
    return {name: start[name] + delta[name] * t for name in start}


def _branch_of(jump, level):
    """What `jump` reads on a piece whose level quantity sits at
    `level` -- design.md section 1's branch column."""
    primitive = jump.primitive
    if primitive == 'floor':
        return float(math.floor(level))
    if primitive == 'ceil':
        return float(math.ceil(level))
    if primitive == 'sign':
        return float((level > 0) - (level < 0))
    if primitive == '%':
        # Not a constant but the integer QUOTIENT: with `q` fixed the
        # node reads `a - q * b`, which is continuous in `t`.
        return float(math.trunc(level))
    return float(_COMPARISONS[primitive](level, 0.0))


def _surfaces(jump, low, high, described, coordinate, inclusive):
    """`jump`'s surfaces between two values of its level quantity."""
    if jump.primitive == 'sign' or jump.primitive in _COMPARISONS:
        first, last = (low, high) if low <= high else (high, low)
        if first < 0.0 < last or (inclusive and first <= 0.0 <= last):
            return (0.0,)
        return ()
    first, last = (low, high) if low <= high else (high, low)
    if not math.isfinite(first) or not math.isfinite(last):
        raise _no_level(jump, described, coordinate)
    span = math.ceil(last) - math.floor(first) - 1
    if span > _MAX_CROSSINGS:
        raise _too_many(described, coordinate, jump, span)
    if inclusive:
        levels = [float(whole)
                  for whole in range(math.floor(first), math.ceil(last) + 1)
                  if first <= whole <= last]
    else:
        levels = [float(whole)
                  for whole in range(math.floor(first) + 1, math.ceil(last))
                  if first < whole < last]
    if jump.primitive == '%':
        # `fmod` is `a - b * trunc(a / b)`, and `trunc` is zero on the
        # whole of (-1, 1): the operator is CONTINUOUS where `a / b`
        # crosses zero and jumps only at a nonzero integer of it.
        levels = [level for level in levels if level != 0.0]
    return levels


def _deduplicated(found):
    """One entry per surface actually reached: a crossing that falls on
    a sub-interval boundary is located twice, from either side."""
    ordered = sorted(found, key=lambda entry: (entry[0], entry[1]))
    kept = []
    for where, level in ordered:
        if kept and kept[-1][1] == level \
                and where - kept[-1][0] <= _CROSSING_TOLERANCE:
            continue
        kept.append((where, level))
    return kept


def _merged(cuts, found, end=1.0):
    """The partition with `found` folded in: two cuts closer than the
    tolerance are ONE, and the partition always ends at exactly `end` --
    1 for a tick's own partition, and the bracket's right end for the
    kink breakpoints located inside one piece of it."""
    ordered = sorted(list(cuts) + list(found))
    kept = [ordered[0]]
    for where in ordered[1:]:
        if where - kept[-1] > _CROSSING_TOLERANCE:
            kept.append(where)
    kept[-1] = end
    return kept


def _kink_level(node):
    """A kink node's LEVEL QUANTITY -- the continuous quantity whose one
    surface, at zero, is where the node changes which operand it
    returns: `x` for `abs(x)`, and `a - b` for `min(a, b)` and
    `max(a, b)`."""
    if node.op == 'abs':
        return node.children[0]
    return ExpressionNode('binop', '-', (node.children[0], node.children[1]))


class _KinkCuts:
    """Where a KINKED quantity's kinks cut a stretch of the tick's path.

    Compiled once, beside the classification that found them: the kink
    nodes in the graph's POSTORDER, each as the level quantity whose zero
    is its breakpoint. A kink nested inside another's level is therefore
    cut FIRST, and on each sub-interval the earlier kinks have already
    produced, the level that follows is AFFINE in the fraction -- so its
    zero is ONE DIVISION, exactly as `JumpPlan._crossings_of` solves an
    affine level. No sampling, no bisection, no further tolerance.

    A breakpoint is NOT a crossing (design.md section 4.3): the quantity
    is continuous there, so it is recorded nowhere, enters no partition
    an increment is summed over, lands no coordinate on a far side and
    counts toward no maximum. It exists only inside a SOLVE.
    """

    __slots__ = ('levels', 'conditional')

    def __init__(self, graph):
        root = as_node(graph)
        ordered = tuple(postorder([root]))
        self.levels = tuple(GraphValue(_kink_level(node))
                            for node in ordered
                            if node.kind == 'call'
                            and node.op in _KINK_CALLS)
        # A kink inside a side of a conditional is located on every piece,
        # chosen or not, and its level may not be computable where its
        # side is not chosen. Such a level cuts nothing there: where its
        # side IS chosen, the quantity's own evaluation raises the same
        # failure, its level being built from the kink's own operands.
        self.conditional = any(node.kind == 'when' for node in ordered)

    def __bool__(self):
        return bool(self.levels)

    def __repr__(self):
        return f'<{len(self.levels)} kinks>'

    def between(self, at, left, right):
        """The breakpoints STRICTLY INSIDE `[left, right]`, sorted and
        merged, where `at(t)` gives the values the levels read at `t`."""
        cuts = [left, right]
        for level in self.levels:
            found = []
            for low_t, high_t in zip(cuts, cuts[1:]):
                if self.conditional:
                    try:
                        low = level.evaluate(at(low_t))
                        high = level.evaluate(at(high_t))
                    except _HELD_FAILURES:
                        continue
                else:
                    low = level.evaluate(at(low_t))
                    high = level.evaluate(at(high_t))
                if high == low or not math.isfinite(low) \
                        or not math.isfinite(high):
                    # A level that does not MOVE over a sub-interval
                    # reaches nothing inside it, which is the same
                    # statement `_Walk._searched` makes of a jump level.
                    continue
                if not min(low, high) < 0.0 < max(low, high):
                    continue
                where = low_t + (high_t - low_t) * (0.0 - low) / (high - low)
                if low_t < where < high_t:
                    found.append(where)
            if found:
                cuts = _merged(cuts, found, right)
        return tuple(cuts[1:-1])


##############################################
# Only what moves along a tick's path is evaluated

# The same operator objects `GraphValue.evaluate` computes with -- reused
# here rather than restated, so a standing or moving node is the
# identical arithmetic either evaluator takes it through.
_PATH_OPERATORS = {'+': operator.add, '-': operator.sub, '*': operator.mul,
                   '/': operator.truediv, '%': math.fmod, '^': operator.pow,
                   '<': operator.lt, '<=': operator.le, '>': operator.gt,
                   '>=': operator.ge, '==': operator.eq, '!=': operator.ne}


def _path_node_value(node, values, computed, standing=None):
    """One node's value, read the same way `GraphValue.evaluate` reads
    it: a child already computed on THIS walk is taken from `computed`,
    and one this walk never visits -- because it stands -- is taken from
    `standing`, the piece's own bound value for it. Same operators, same
    dispatch, so the float is the one the whole-graph walk gives."""
    if node.kind == 'num':
        return float(node.text)
    if node.kind == 'profile':
        return node.value
    if node.kind == 'name':
        if node.text not in values:
            raise ValueError(f'Unresolved motion input {node.text[:80]!r}')
        return float(values[node.text])
    args = []
    for child in node.children:
        args.append(computed[child] if child in computed else standing[child])
    if node.kind == 'binop':
        return _PATH_OPERATORS[node.op](*args)
    if node.kind == 'unary':
        return -args[0] if node.op == '-' else +args[0]
    if node.kind == 'call' and node.op in SYMBOLIC_BUILTINS:
        # Every path argument is already numeric. The numeric faces of
        # motion_math.min/max call these very built-ins after classifying
        # the operands; repeat neither classification for every sample.
        if node.op == 'min':
            return min(*args) if len(args) == 2 else motion_math.min(*args)
        if node.op == 'max':
            return max(*args) if len(args) == 2 else motion_math.max(*args)
        return getattr(motion_math, node.op)(*args)
    if node.kind == 'call' and node.op == 'profileOverlap':
        from machinome.simulation.profile import _profile_call
        return _profile_call(*args)
    if node.kind == 'when':
        return _chosen(*args)
    raise ValueError(f'Cannot numerically resolve {node!r}')


def _chosen(condition, something, otherwise):
    """The conditional's value: `something` where the condition is not
    zero."""
    return something if condition != 0 else otherwise


def _held_path_node_value(node, values, computed, index, standing=None):
    """`_path_node_value` holding a failure rather than raising it, for a
    graph holding a conditional (`GraphValue._evaluated_holding`'s rule):
    a conditional takes its chosen side's value or failure, any other node
    consuming a failure holds the earliest, and an operation that fails
    is held at its postorder `index`."""
    args = [computed[child] if child in computed else standing[child]
            for child in node.children]
    if node.kind == 'when':
        if type(args[0]) is _Held:
            return args[0]
        return _chosen(*args)
    held = _earliest(args)
    if held is not None:
        return held
    try:
        return _path_node_value(node, values, computed, standing)
    except _HELD_FAILURES as failure:
        return _Held(failure, index)


def _held_moving_path_value(program, standing, values, positions):
    """`_moving_path_value` holding failures, for a graph holding a
    conditional: `positions` is each moving node's postorder index, so the
    failure a root raises is the earliest it depends on."""
    computed = [None] * len(program)
    for index, (kind, operand, children) in enumerate(program):
        if kind == 0:
            value = float(operand)
        elif kind == 1:
            if operand not in values:
                value = _Held(ValueError(
                    f'Unresolved motion input {operand[:80]!r}'),
                    positions[index])
            else:
                value = float(values[operand])
        else:
            args = [computed[position] if moving else standing[position]
                    for moving, position in children]
            if operand is _chosen:
                value = (args[0] if type(args[0]) is _Held
                         else _chosen(*args))
            else:
                value = _earliest(args)
                if value is None:
                    try:
                        value = operand(*args)
                    except _HELD_FAILURES as failure:
                        value = _Held(failure, positions[index])
        computed[index] = value
    if type(computed[-1]) is _Held:
        raise computed[-1].failure
    return computed[-1]


def _visited(count):
    """One `_PathValue.at` charges `count` node visits and reports them
    here -- the seam `tests.base.graph_node_visits` patches, because a
    bound path's fast walk never calls `postorder` and so is invisible to
    a probe that only counts postorder steps."""


@dataclass(frozen=True)
class _StandingBindSnapshot:
    """One successful first-point bind, owned by its running constraint."""

    root: ExpressionNode
    moving: frozenset
    names: tuple
    bits: tuple
    nodes: tuple
    order: tuple
    program: tuple
    standing_nodes: tuple
    standing_values: tuple


def _standing_input_bits(names, values):
    """Exact finite input identity, or no proof that standing nodes agree."""
    try:
        # Do not call an arbitrary object's __float__ merely to test the
        # cache: a conversion may have side effects or a changing result.
        operands = tuple(values[name] for name in names)
        if any(type(value) not in (bool, int, float) for value in operands):
            return None
        numbers = tuple(float(value) for value in operands)
        if not all(math.isfinite(value) for value in numbers):
            return None
        return tuple(struct.pack('!d', value) for value in numbers)
    except (KeyError, TypeError, ValueError, OverflowError, struct.error):
        return None


def _path_input_bits(names, values):
    """Decline custom mappings before checking a path-local bind entry."""
    return _standing_input_bits(names, values) if type(values) is dict else None


def _moving_path_value(program, standing, values):
    """The positional moving program used at bind and later samples."""
    computed = [None] * len(program)
    for index, (kind, operand, children) in enumerate(program):
        if kind == 0:
            value = float(operand)
        elif kind == 1:
            if operand not in values:
                raise ValueError(f'Unresolved motion input {operand[:80]!r}')
            value = float(values[operand])
        else:
            args = [computed[position] if moving else standing[position]
                    for moving, position in children]
            value = operand(*args)
        computed[index] = value
    return computed[-1]


class _PathValue:
    """One compiled graph followed along ONE tick's path.

    Built where the path is known, from the names the tick MOVES. Every
    node none of whose sources move is a constant of the path -- computed
    ONCE, from the piece's own inputs, in `bind` -- and read back at every
    later point of that piece; only the nodes that move are evaluated per
    point, in `at`. The arithmetic is unchanged, node for node and
    operator for operator, so a node's value is the SAME FLOAT whether it
    is computed once or many times.

    Structure -- which nodes move -- is decided ONCE, in the walk `bind`
    makes for the piece's own first point: the same postorder walk
    `GraphValue.evaluate` would have made anyway, so deciding it costs a
    boolean per node and nothing else. Standing VALUES are re-bound every
    piece, because a branch placeholder is a constant only there; `bind`
    is called once per piece and `at` for every later point of it. No
    cache outlives the object, and the object itself never outlives the
    tick that built it.
    """

    __slots__ = ('root', 'moving', 'order', 'standing', 'nodes',
                 'program', 'standing_nodes', 'standing_values', '_last_bind',
                 'holding', '_positions')

    def __init__(self, graph, moving):
        self.root = as_node(graph)
        self.moving = frozenset(moving)
        self.order = None       # decided on the first `bind`; a tuple of
                                # the nodes that MOVE, in postorder.
        self.standing = {}      # this piece's non-moving node values.
        self.nodes = None       # full immutable order, after a successful bind.
        self.program = None     # moving nodes, operation, positional children.
        self.standing_nodes = None
        self.standing_values = None
        # The latest successful first point of THIS short-lived path only.
        self._last_bind = None
        # Whether this piece's standing part holds a failure: only a graph
        # holding a conditional ever does, where a side not chosen fails.
        self.holding = False
        self._positions = None

    def bind(self, values):
        """A new piece: recompute the standing part under `values` --
        this piece's own branches included -- deciding, the first time
        ever, which nodes move in the very same walk. Returns the root's
        value at `values`, exactly what `GraphValue.evaluate` would have
        returned for this point.

        A graph holding a conditional whose eager walk fails is walked
        again holding failures, as `GraphValue.evaluate` does: a standing
        failure is kept, and raised only where a chosen side consumes it.
        """
        try:
            return self._bind(values, False)
        except _HELD_FAILURES:
            if not _holds_a_conditional(self.root):
                raise
            return self._bind(values, True)

    def _bind(self, values, holding):
        previous = self._last_bind
        if (previous is not None and self.root is previous[0] and
                self.moving == previous[1]):
            current_bits = _path_input_bits(previous[2], values)
            if current_bits is not None and current_bits == previous[3]:
                return previous[4]
        computed = {}
        standing = {}
        deciding = self.order is None
        moves = {} if deciding else None
        order = [] if deciding else None
        known = None if deciding else frozenset(self.order)
        gathered = [] if self.nodes is None else None
        sequence = postorder([self.root]) if gathered is not None else self.nodes
        for index, node in enumerate(sequence):
            if gathered is not None:
                gathered.append(node)
            if holding:
                computed[node] = _held_path_node_value(node, values,
                                                       computed, index)
            else:
                computed[node] = _path_node_value(node, values, computed)
            if deciding:
                if node.kind == 'name':
                    node_moves = node.text in self.moving
                else:
                    node_moves = any(moves[child] for child in node.children)
                moves[node] = node_moves
                if node_moves:
                    order.append(node)
                else:
                    standing[node] = computed[node]
            elif node not in known:
                standing[node] = computed[node]
        result = computed[self.root]
        if type(result) is _Held:
            # The root's own failure: nothing is published, as when the
            # eager walk raises.
            raise result.failure
        if deciding:
            new_order = tuple(order)
            standing_nodes = tuple(standing)
            moving_positions = {node: index for index, node in enumerate(new_order)}
            standing_positions = {node: index for index, node in enumerate(standing_nodes)}
            program = tuple(
                (node, tuple(
                    (True, moving_positions[child]) if child in moving_positions
                    else (False, standing_positions[child])
                    for child in node.children))
                for node in new_order)
            # 0 = literal, 1 = input name, 2 = the already selected
            # numeric operation. Keep each node's child positions and
            # original postorder; only dispatch is prepared once.
            instructions = []
            for node, children in program:
                if node.kind == 'num':
                    instructions.append((0, node.text, children))
                elif node.kind == 'name':
                    instructions.append((1, node.text, children))
                elif node.kind == 'profile':
                    # Profile leaves are standing by construction; this is
                    # only reachable if a malformed graph marks one moving.
                    raise ValueError('A profile value cannot move')
                elif node.kind == 'binop':
                    instructions.append((2, _PATH_OPERATORS[node.op], children))
                elif node.kind == 'unary':
                    instructions.append((2, operator.neg if node.op == '-'
                                         else operator.pos, children))
                elif node.kind == 'call' and node.op in SYMBOLIC_BUILTINS:
                    if node.op == 'min':
                        operation = min if len(children) == 2 else motion_math.min
                    elif node.op == 'max':
                        operation = max if len(children) == 2 else motion_math.max
                    else:
                        operation = getattr(motion_math, node.op)
                    instructions.append((2, operation, children))
                elif node.kind == 'call' and node.op == 'profileOverlap':
                    from machinome.simulation.profile import _profile_call
                    instructions.append((2, _profile_call, children))
                elif node.kind == 'when':
                    instructions.append((2, _chosen, children))
                else:
                    raise ValueError(f'Cannot numerically resolve {node!r}')
            instructions = tuple(instructions)
        else:
            standing_nodes = self.standing_nodes
        standing_values = tuple(standing[node] for node in standing_nodes)
        held = holding and any(type(value) is _Held
                               for value in standing_values)
        # Publish only after a complete eager evaluation and a complete
        # structural build. A failed rebind leaves the previous piece intact.
        if deciding:
            self.order = new_order
            self.program = instructions
            self.standing_nodes = standing_nodes
        self.standing = standing
        self.standing_values = standing_values
        self.holding = held
        # Each piece still computes every node from its own values. Only the
        # DAG order is reused, and a failed first bind never publishes it.
        if gathered is not None:
            self.nodes = tuple(gathered)
        names = (previous[2] if previous is not None and
                 self.root is previous[0] and self.moving == previous[1]
                 else tuple(sorted({node.text for node in self.nodes
                                    if node.kind == 'name'})))
        bits = _path_input_bits(names, values)
        self._last_bind = ((self.root, self.moving, names, bits, result)
                           if bits is not None else None)
        return result

    def standing_snapshot(self, values):
        """A bounded owner's reusable standing result after a successful bind."""
        if self.order is None or self.holding:
            return None
        names = tuple(sorted({node.text for node in self.standing_nodes
                              if node.kind == 'name'}))
        bits = _standing_input_bits(names, values)
        if bits is None:
            return None
        return _StandingBindSnapshot(
            self.root, self.moving, names, bits, self.nodes, self.order,
            self.program, self.standing_nodes, self.standing_values)

    def bind_from(self, values, previous):
        """Bind the first point from identical standing inputs, or miss.

        No path state is published before the moving first point succeeds.
        A miss does not inspect a graph operation: its caller performs the
        original eager full bind, preserving that walk's first error.
        """
        if (previous is None or self.root is not previous.root or
                self.moving != previous.moving or
                _standing_input_bits(previous.names, values) != previous.bits):
            return False, None
        try:
            result = (_moving_path_value(previous.program,
                                         previous.standing_values, values)
                      if previous.order else previous.standing_values[-1])
        except _HELD_FAILURES:
            if not _holds_a_conditional(self.root):
                raise
            # A side not chosen failed: a miss, and the full bind holds it.
            return False, None
        self._last_bind = None
        self.holding = False
        self.order = previous.order
        self.nodes = previous.nodes
        self.program = previous.program
        self.standing_nodes = previous.standing_nodes
        self.standing_values = previous.standing_values
        self.standing = ({self.root: result} if not previous.order else {})
        return True, result

    def at(self, values):
        """A later point of the SAME piece: walk only the nodes that
        move, in the same postorder `bind` decided, reading a standing
        child back from the value this piece bound. A graph with no
        moving node at all returns its standing root without walking."""
        if not self.order:
            _visited(0)
            return self.standing[self.root]
        if self.holding:
            result = _held_moving_path_value(
                self.program, self.standing_values, values, self._held_at())
        else:
            try:
                result = _moving_path_value(self.program,
                                            self.standing_values, values)
            except _HELD_FAILURES:
                if not _holds_a_conditional(self.root):
                    raise
                result = _held_moving_path_value(
                    self.program, self.standing_values, values,
                    self._held_at())
        _visited(len(self.order))
        return result

    def _held_at(self):
        """Each moving node's postorder index, for a walk holding
        failures: decided once, on the first such walk."""
        if self._positions is None:
            index = {node: position for position, node
                     in enumerate(self.nodes)}
            self._positions = tuple(index[node] for node in self.order)
        return self._positions


def _leveled(compute, jump, described, coordinate):
    """`JumpPlan._level`'s refusal rules, over any way of computing the
    raw level -- a plain graph evaluation or a bound path's point --
    unchanged either way: a division by zero refuses the tick, and an
    integer-branch primitive refuses a level that is not a finite
    number."""
    try:
        level = compute()
    except ZeroDivisionError:
        raise _no_level(jump, described, coordinate) from None
    if jump.primitive in ('floor', 'ceil', '%') \
            and not math.isfinite(level):
        raise _no_level(jump, described, coordinate,
                        'a level quantity that is not a finite number')
    return level


def _moving_names(delta):
    """The names a tick's path MOVES: a source whose increment is
    non-zero -- the run's own statement, never inferred."""
    return frozenset(name for name, value in delta.items() if value)


class _LevelPaths:
    """One jump plan's LEVEL path values, over one caller's own scope --
    an `increment`/`cuts` call, or the outer layer of one self-read walk.

    A jump's path value is built on its first use here and kept for the
    rest of that scope; its structure is therefore decided once even
    though the plan itself is compiled once and reused over many ticks --
    this object is not. Its standing part is re-bound whenever the piece
    identifying it changes underneath it.

    A piece is identified by a token from `new_piece`, a monotonic
    counter -- NEVER a transient dict's `id()`. A piece dict such as
    `inner` or `branches` is typically unreferenced the moment its scope
    moves to the next piece, and CPython is then free to hand an
    UNRELATED later dict the exact same address: keying a piece by
    `id()` let a stale standing value from an earlier, already-freed
    piece answer for a later one that happened to reuse its memory --
    the actual bug this class was rewritten to close (evidence.md,
    task 6.1's first red run against `Clearing`).
    """

    __slots__ = ('moving', 'paths', 'bound', 'counter')

    def __init__(self, moving):
        self.moving = frozenset(moving)
        self.paths = {}
        self.bound = {}
        self.counter = 0

    def new_piece(self):
        """A fresh token, never reused for the life of this object."""
        self.counter += 1
        return self.counter

    def value(self, jump, piece, values, described, coordinate):
        path = self.paths.get(jump.placeholder)
        if path is None:
            path = _PathValue(jump.argument, self.moving)
            self.paths[jump.placeholder] = path
        bind = self.bound.get(jump.placeholder) != piece
        if bind:
            self.bound[jump.placeholder] = piece
        return _leveled(lambda: path.bind(values) if bind else path.at(values),
                        jump, described, coordinate)


def _on_surface(jump, level):
    """Whether a jump node's level sits EXACTLY on one of its surfaces.

    Asked only at a piece's LEFT END under a self-read, where the value
    is the coordinate's own retained one and the question is which
    branch the piece begins under -- never of a midpoint, which is a
    point genuinely inside its piece.
    """
    if jump.primitive == 'sign' or jump.primitive in _COMPARISONS:
        return level == 0.0
    if not math.isfinite(level):
        return False
    if jump.primitive == '%' and level == 0.0:
        # `%` is continuous where `a / b` crosses zero, so zero is not
        # one of its surfaces.
        return False
    return level == math.floor(level)


def _ordinal(value):
    """A float as the integer its bits order by, so two floats can be
    bisected in FLOAT space: adjacent floats differ by one here, at any
    magnitude, with no tolerance anywhere."""
    whole = struct.unpack('<q', struct.pack('<d', value))[0]
    return whole if whole >= 0 else -(2 ** 63) - whole


def _from_ordinal(whole):
    if whole < 0:
        whole = -(2 ** 63) - whole
    return struct.unpack('<d', struct.pack('<q', whole))[0]


def far_side_of(branch_at, near, own_star, direction, unlanded, scale=0.0):
    """The nearest representable value on the FAR side of a surface.

    `branch_at(value)` reads the jump node's branch at one value of the
    quantity being landed; `near` is the branch on the side the value
    came from; `direction` points locally from near to far; `unlanded` builds
    the invariant error for a bracket that cannot be found.

    Membership of a value in the far side is decided by EVALUATING the
    branch there, never by comparing the value to the surface: a solved
    value at which the branch has already changed IS the landing, a
    strict comparison against a representable threshold lands on the
    next value beyond it, and a non-strict one lands on the threshold
    itself. The bisection runs in FLOAT ORDINAL space, so adjacent
    floats differ by one at any magnitude and no tolerance is involved.

    `scale` is the SEGMENT the landing sits on -- the largest magnitude
    among the ends of the path being walked -- and it sizes the first
    step of the bracket search, together with the landed value's own.
    The step must be a distance THIS segment can express: the ulp of a
    value that happens to be `0.0` is a denormal, and two hundred
    doublings of it reach about 1e-263, which is no distance at all on a
    segment a millimetre long. Scaling by the segment rather than by the
    landed value alone is what lets a bank standing at exactly zero
    report its stop instead of raising a broken invariant (OpenSpec
    change ``publish-the-clocked-machine``, closure 1). A caller that
    passes no `scale` keeps the value's own ulp exactly as before, which
    is what `_Walk._far_side` does: no running landing moves.

    Extracted from `_Walk._far_side`, which still calls it, so the
    clocked event solver lands a request path by the SAME walk rather
    than a second one (OpenSpec change ``declare-the-state``).
    """
    step = math.ulp(max(abs(own_star), abs(scale)))
    if branch_at(own_star) != near:
        # The segment's arithmetic already landed PAST the surface,
        # which it does about as often as it lands short, so the
        # bracket is sought in both directions.
        far, inside = own_star, None
        for power in range(_WALK_STRIDES):
            candidate = own_star - direction * step * (2 ** power)
            if branch_at(candidate) == near:
                inside = candidate
                break
        if inside is None:
            # Unreachable by construction, and loud rather than
            # silent because of it: the cut exists because the level
            # crossed this surface, so the branch differs somewhere
            # on either side of it, and 200 doublings of a ulp cover
            # every distance a double expresses. No test can reach
            # this; committing `own_star` instead would commit a
            # value the design says is never committed.
            raise unlanded()
    else:
        inside, far = own_star, None
        for power in range(_WALK_STRIDES):
            candidate = own_star + direction * step * (2 ** power)
            if branch_at(candidate) != near:
                far = candidate
                break
        if far is None:
            raise unlanded()
    low, high = _ordinal(inside), _ordinal(far)
    while abs(high - low) > 1:
        middle = (low + high) // 2
        if branch_at(_from_ordinal(middle)) == near:
            low = middle
        else:
            high = middle
    return _from_ordinal(high)


def _too_many(described, coordinate, jump, count):
    failure = TooManyCrossings(
        f'{described}: over one tick {coordinate} would cross {count} '
        f"surfaces of {jump.primitive}, more than the {_MAX_CROSSINGS} a "
        f'single law is admitted in one tick. A dt that coarse is not '
        f'resolving the mechanism: the crossings between the frames are '
        f'what a jump law is FOR. Step in smaller ticks. The tick '
        f'committed nothing: the bank, the tick count and the tree stand '
        f'as they were.')
    # The count travels on the error as well as in its message, so a
    # caller that states the same judgement in its OWN words -- the
    # clocked solver's request refusal -- says the number this raise
    # reached rather than guessing one.
    failure.count = count
    return failure


def _unlanded(described, coordinate, jump):
    return LandingInvariantError(
        f'{described}: {coordinate} was cut at a surface of '
        f'{jump.primitive} and no value within {_WALK_STRIDES} doublings '
        f'of a ulp of the segment\'s own arithmetic reads the other '
        f'branch, so the cut placed the coordinate nowhere. The level '
        f'crossed that surface, so this is a broken invariant of the run '
        f'rather than a dt that is too coarse. The tick committed '
        f'nothing: the bank, the tick count and the tree stand as they '
        f'were.')


def _no_level(jump, described, coordinate, reason=None):
    what = reason or ('a divisor of zero' if jump.primitive == '%'
                      else 'a division by zero in its level quantity')
    return UnsupportedLaw(
        f"{described}: its {jump.primitive} meets {what} somewhere on this "
        f'tick\'s path, so there is no level quantity to locate a crossing '
        f'on -- fmod(a, 0) is nan and a / 0 is nothing at all. The tick '
        f'committed nothing and {coordinate} stands where it stood: state '
        f'the relation so the divisor never reaches zero.')


def _law_call(edge, driven, evaluate, inputs):
    """Classify only a compiled law evaluation, never a Bound or pose."""
    try:
        value = evaluate(inputs)
    except UnsupportedLaw:
        raise
    except ValueError as error:
        raise UnsupportedLaw(
            f'{edge.description}, stated by {edge.stated_by}: law for '
            f'{driven} cannot be evaluated: {error}. The tick committed '
            'nothing.') from error
    if isinstance(value, float) and not math.isfinite(value):
        raise UnsupportedLaw(
            f'{edge.description}, stated by {edge.stated_by}: law for '
            f'{driven} returned {value!r}, not a finite number. The tick '
            'committed nothing.')
    return value


##############################################
# The control table


# The window inside which the two directions of the ratio measurement
# are called one number, RELATIVE. Deliberately not the program's own
# `agreement`: that is the window inside which two increments of one
# movement are equal, and this is a two-sided finite difference over a
# law the authority explicitly permits to curve. `1e-3` catches a kink,
# a jump and a one-way law at rest, and admits curvature.
_CONTROL_AGREEMENT = 1e-3

# The displacement a ratio is measured with, in the BANK's own units. A
# power of two, so the division by it is exact and a composed affine
# chain publishes the exact product rather than a rounded neighbour.
_CONTROL_DISPLACEMENT = 2.0 ** -20


def _control_displacement(declaration):
    """`(native, design)`: how far to displace this input in the bank's
    own units, and what that displacement is worth in design units.

    An INTEGER driver counts whole native units, so it is displaced by
    one of them; anything smaller rounds to nothing and would read as a
    part that does not move. Everything else takes the power-of-two
    displacement.
    """
    native = 1.0 if declaration.dtype is int else _CONTROL_DISPLACEMENT
    design = native if declaration.scale is None \
        else native * declaration.scale
    return native, design


class _Control:
    """One control, compiled: what a consumer needs to draw the
    gesture and to issue the request.

    `part` and `joint` are TUPLES OF NODE NAMES from the document's own
    root down, because a node name is not always a legal identifier and
    a consumer walks the document's tree by name anyway; `coordinate`
    and `input` are dotted qualified ids, because they are expression
    names and must be. `axis` and `origin` are in the JOINT NODE's own
    frame, being exactly the values `Joint.place` built the placement
    from.

    `span` is the half-open pair of indices identifying that placement
    inside the joint node's own `operations`, or `None` where there is
    nothing to distinguish: a single inferred rotational joint turns its
    own axis and its own pivot into themselves, so the joint node's
    whole world matrix carries them correctly and the legacy entry says
    nothing more. A translational coordinate, and any coordinate the
    author SELECTED, needs the block named: the frame that carries the
    gesture is the parent's world matrix composed with the operations
    AFTER the block, and an inner joint's motion must never be applied
    to an outer joint's line.
    """

    __slots__ = ('kind', 'name', 'part', 'joint', 'coordinate', 'axis',
                 'origin', 'span', 'instruction', 'input')

    def __init__(self, kind, name, part, joint, coordinate, axis, origin,
                 span=None, instruction=None, input=None):
        self.kind = kind
        self.name = name
        self.part = part
        self.joint = joint
        self.coordinate = coordinate
        self.axis = axis
        self.origin = origin
        self.span = span
        self.instruction = instruction
        self.input = input

    def __repr__(self):
        return (f'<{self.kind} {self.name!r} on {".".join(self.part)} '
                f'about {self.coordinate}>')


class ControlError(ValueError):
    """A control the compiled program cannot resolve."""


def _compiled_controls(root, program, coordinates, controls, instructions):
    """Every declared control, compiled, in QUALIFIED NAME order.

    A control whose part THIS RENDER OMITTED is left out rather than
    refused: `omit()` leaves a node "not linked, built, exported, fused
    or serialized", so the document genuinely does not contain that part
    and `--set covers=false` on a machine with a control on the lid must
    still build. Every OTHER way a part could fail to resolve was
    already refused at class definition, so this cannot hide a
    misdeclaration.
    """
    owners = {}
    for identifier, (node, name) in coordinates.items():
        owners.setdefault(id(node), {})[name] = identifier
    found = []
    for name in sorted(controls):
        declaring, path, control = controls[name]
        try:
            part_node = control.part._walk(declaring)
        except CouplingError as failure:
            raise ControlError(
                f"the control '{name}' names a part that does not resolve "
                f"on the effective tree: {failure}") from failure
        try:
            part_path = instance_path(part_node, root)
        except DriverIdError:
            # Not linked under the root: this render omitted it.
            continue
        if control.coordinate is None:
            joint_node, joint = _posing_joint(part_node, root, owners, name,
                                              control)
        else:
            joint_node, joint = _selected_joint(part_node, root, owners,
                                                name, control, declaring)
        coordinate = owners[id(joint_node)][coordinates_of(joint)[0]]
        axis, origin = _placed_geometry(joint_node, joint)
        entry = dict(
            kind=control.control_kind, name=name, part=part_path,
            joint=instance_path(joint_node, root), coordinate=coordinate,
            axis=axis, origin=origin,
            span=_published_span(joint_node, joint, name, control,
                                 program, coordinate))
        if control.control_kind == 'button':
            entry['instruction'] = _checked_instruction(
                name, path, control, instructions)
        else:
            entry['input'] = _checked_input(
                name, path, control, declaring, program, coordinate)
        found.append(_Control(**entry))
    return tuple(found)


def _posing_joint(part_node, root, owners, name, control):
    """The nearest ancestor-or-self of the part whose joint the run
    banks, and that joint.

    A part moved only by an author's own `render()` arithmetic over a
    plain port is refused here deliberately: a control's gesture is a
    JOINT's motion, and a hand-written rotation is not one.
    """
    current = part_node
    while True:
        owned = owners.get(id(current))
        if owned is not None:
            break
        parent = getattr(current, '_parent', None)
        if current is root or parent is None:
            raise ControlError(
                f"the control '{name}' is on "
                f"{type(part_node).__name__} '{part_node.name}' "
                f"({control.part.written}), and nothing the run owns moves "
                f"that part: no ancestor of it, and not the part itself, "
                f"declares a joint whose coordinate the run banks. A "
                f"control's gesture is a joint's motion -- a part posed by "
                f"a plain port an author's own render() turns is not one.")
        current = parent
    joints = declared_joints(type(current))
    if len(joints) > 1:
        raise ControlError(
            f"the control '{name}' is on a part posed by "
            f"{type(current).__name__} '{current.name}', which declares "
            f"{len(joints)} joints -- {', '.join(joints)} -- that compose "
            f"one motion between them. A control names ONE coordinate, and "
            f"neither of those is it: say which of them this control means "
            f"with coordinate=, or declare the control on a part posed by "
            f"a single joint.")
    joint = next(iter(joints.values()))
    owned = coordinates_of(joint)
    if len(owned) > 1:
        raise ControlError(
            f"the control '{name}' is on a part posed by the joint "
            f"'{joint.name}' of {type(current).__name__} "
            f"'{current.name}', which owns {len(owned)} coordinates -- "
            f"{', '.join(owned)}. A control names ONE coordinate, and a "
            f"free body's six are not one gesture.")
    return current, joint


def _selected_joint(part_node, root, owners, name, control, declaring):
    """The joint the author SELECTED, and the node it poses.

    Selection reaches exactly as far as inference does and no further:
    the joint must pose the touched part or one of its ancestors in this
    same tree, the run must bank its coordinate, and it must own one.
    What it adds is the CHOICE between the freedoms of one body, which
    no walk up the tree can make -- and the reach past a nearer joint to
    the one a hand actually means, which a walk up the tree would pass
    on its way and never reconsider.
    """
    joint = control.selected_declaration
    # Duck-typed on the dict of coordinates a JOINT owns, before
    # anything else: a derived coordinate of a child owns `coordinate`
    # and passes the declaration check, and asking it for the
    # coordinates a joint owns would fail as an attribute error rather
    # than as a refusal naming the control.
    owned = getattr(joint, 'coordinates', None)
    if not isinstance(owned, dict) or not owned:
        raise ControlError(
            f"the control '{name}' names '{control.selected}', which is "
            f"not a joint. A control's gesture is a JOINT's motion -- a "
            f"Revolute, a Prismatic, or another declaration that poses a "
            f"body -- and a derived coordinate, computed from the ones "
            f"that do, poses nothing.")
    try:
        node = control.selected_node(declaring)
    except CouplingError as failure:
        raise ControlError(
            f"the control '{name}' selects a joint that does not resolve "
            f"on the effective tree: {failure}") from failure
    current = part_node
    while current is not node:
        parent = getattr(current, '_parent', None)
        if current is root or parent is None:
            raise ControlError(
                f"the control '{name}' is on "
                f"{'.'.join(instance_path(part_node, root))} "
                f"({control.part.written}) and names the coordinate "
                f"'{control.selected}', which poses neither that part nor "
                f"any ancestor of it. A control's gesture is the motion of "
                f"the part a hand takes hold of; a selection says WHICH of "
                f"that part's own freedoms is meant, and cannot reach "
                f"sideways to another mechanism.")
        current = parent
    declared = declared_joints(type(node))
    # The written reference was checked at class definition. A subclass or
    # declaration site can replace its named joint on the realized body.
    joint = declared.get(joint.name)
    if joint is None:
        known = ', '.join(declared) or 'none'
        raise ControlError(
            f"the control '{name}' names the coordinate "
            f"'{control.selected}', which is not a joint of "
            f"{type(node).__name__} '{node.name}'. A control's gesture is "
            f"a joint's motion; {type(node).__name__} declares: {known}.")
    owned = tuple(joint.coordinates)
    if len(owned) > 1:
        raise ControlError(
            f"the control '{name}' names the joint '{control.selected}', "
            f"which owns {len(owned)} coordinates -- {', '.join(owned)}. A "
            f"control names ONE coordinate, and naming the joint a free "
            f"body floats on does not choose one of its six.")
    if owned[0] not in owners.get(id(node), {}):
        raise ControlError(
            f"the control '{name}' names the coordinate "
            f"'{control.selected}', which the run does not bank. A "
            f"control's gesture is a coordinate the run owns and commits; "
            f"nothing else poses a part.")
    return node, joint


def _published_span(node, joint, name, control, program, coordinate):
    """The half-open pair of operation indices identifying this joint's
    complete placement on `node`, or `None` where the entry publishes
    none.

    An INFERRED ROTATIONAL control publishes none, and that is what
    keeps every entry published before this change byte-identical: its
    joint is the only one on its node, and a rotation carries its own
    axis and its own pivot into themselves, so the joint node's whole
    world matrix is already the gesture's frame. Everything else needs
    the block named -- a translation moves the pivot of an inner joint,
    and an inner rotation turns the line of an outer one.

    The block is read off the placement's OWN ownership marks: every
    operation a joint places carries the slot its declaration holds
    (ADR-093, ADR-114), so the indices come from the thing that placed
    them and never from searching a published expression for a
    coordinate's name. An operation a sweep or a checkpoint restore has
    dropped would leave a block that is not one contiguous run, and that
    is refused rather than published as an invented frame.
    """
    domain = program.declared.get(coordinate, (None, None))[1]
    if control.coordinate is None and domain != 'translational':
        return None
    slot = list(declared_joints(type(node))).index(joint.name)
    indices = [index for index, operation in enumerate(node.operations)
               if getattr(operation, '_motion', False)
               and getattr(operation, '_joint_slot', None) == slot]
    if not indices or indices[-1] - indices[0] + 1 != len(indices):
        found = ('places none of that node\'s operations' if not indices
                 else f'places {len(indices)} of that node\'s operations '
                      f'and they are not one contiguous run')
        raise ControlError(
            f"the control '{name}' is about the coordinate "
            f"'{coordinate}', and the placement it names cannot be "
            f"identified on {type(node).__name__} '{node.name}': its joint "
            f"'{joint.name}' {found}. A gesture's frame is the operations "
            f"OUTSIDE its own placement, so a block that is not exactly "
            f"this coordinate's is refused rather than published as an "
            f"invented frame.")
    block = [node.operations[index] for index in indices]
    if any(getattr(operation, '_joint_length', None) != len(block)
           or getattr(operation, '_joint_index', None) != offset
           for offset, operation in enumerate(block)):
        raise ControlError(
            f"the control '{name}' names the coordinate '{coordinate}', "
            f"but joint '{joint.name}' on {type(node).__name__} "
            f"'{node.name}' does not retain its complete ordered placement. "
            f"A truncated, duplicated or reordered pivot cannot publish "
            f"a gesture's frame.")
    return indices[0], indices[-1] + 1


def _placed_geometry(node, joint):
    """The axis and the point `Joint.place` turned the node about,
    both in the node's OWN frame.

    Exactly `place`'s own two lines, including the SITE carry: a joint
    stated by the declaring parent has its axis and anchor carried
    through the inverse of the node's rest placement before the
    placement is built, so publishing what the site WROTE would give a
    consumer the wrong line.
    """
    anchor = joint.arguments(node)[1]
    axes = joint.axes(node)
    points = joint.carried_points(node, anchor)
    if joint._declared_at_site:
        axes, points = joint._carry(node, axes, points)
    return tuple(axes[0]), tuple(points[0])


def _checked_instruction(name, path, control, instructions):
    """A button's instruction, qualified through the DECLARING node's
    own path -- the rule `instructions_table` already applies to a
    target name, applied to a name."""
    qualified = '.'.join(path + (control.instruction,))
    if qualified in instructions:
        return qualified
    known = ', '.join(sorted(instructions)) or 'none'
    raise ControlError(
        f"the control '{name}' is a button for the instruction "
        f"'{qualified}', which nothing in this tree declares. A button "
        f"references an instruction and never repeats its definition; the "
        f"declared instructions are: {known}.")


def _checked_input(name, path, control, declaring, program, coordinate):
    """A drag's input, qualified through the declaring node's path,
    with the two things a DRAG needs of it checked: the coordinate moves
    the way this gesture does, and this input reaches it."""
    unit, domain = program.declared.get(coordinate, (None, None))
    required = control.required_domain
    if domain != required:
        raise ControlError(
            f"the control '{name}' is a {type(control).__name__} on the "
            f"coordinate '{coordinate}', whose domain is {domain!r} and "
            f"not {required!r}. A Turn is a drag ABOUT a rotational "
            f"coordinate and a Slide is a drag ALONG a translational one; "
            f"declare the gesture the part actually makes, or name the "
            f"coordinate it is about with coordinate=.")
    identifier = driver_id(path, control.local_input_of(type(declaring)))
    reaching = program.sources.get(program.keys[coordinate], frozenset())
    if identifier not in reaching:
        reach = ', '.join(sorted(reaching)) or 'no input at all'
        raise ControlError(
            f"the control '{name}' moves the coordinate '{coordinate}' "
            f"with the input '{identifier}', which does not reach it "
            f"through the compiled program. The inputs that DO reach "
            f"'{coordinate}' are: {reach}.")
    return identifier


def _declared_coordinates(coordinates):
    """Each banked coordinate's declared `(unit, domain)`.

    Read here, once, off the port the joint owns: the document publishes
    both beside the coordinate's rest value, and a consumer's readouts
    and jog controls then need no second reading of the tree. The unit,
    a label, is read as its text, which is what is published.
    """
    from machinome.motion.ports import get_coordinate
    from machinome.units.label import _published

    return {identifier: (_published(get_coordinate(node, name).unit),
                         get_coordinate(node, name).domain)
            for identifier, (node, name) in coordinates.items()}


##############################################
# The span table


#: What a refusal from the bound compile calls the authority it speaks
#: for. A clocked simulation banks no coordinate, so a refusal raised on
#: its behalf must not say "the run"; the running messages are this
#: default and are unchanged character for character (OpenSpec change
#: ``a-bound-stops-the-request``, task 2.5).
_THE_RUN = 'the run'


def _compiled_spans(root, inputs, coordinates, authority=_THE_RUN):
    """`(qualified id, low, high, unit)` for every banked coordinate
    whose joint declares a range, resolved ONCE -- and, per bound that
    READS other coordinates, the ids it reads.

    Each bound is a number, `None` for unbounded on that side, or an
    expression GRAPH over the coordinate's own qualified id and, for a
    `Bound`, the qualified ids of what it reads -- compiled here exactly
    as a law is, and for the same two reasons: what the expression
    cannot say is refused now rather than every tick, and a graph is
    what a version 5 document publishes beside the coordinate table.

    `root` is here because qualifying a read's owning node means
    `instance_path(node, root)`, the same path `_qualified` takes; the
    bank ids a read may name are the inputs and the joint coordinates
    together.
    """
    from machinome.motion.joints import Bound

    bank = set(inputs) | set(coordinates)
    found = []
    reads = {}
    for identifier, (node, name) in sorted(coordinates.items()):
        for joint in declared_joints(type(node)).values():
            if name not in joint.coordinates:
                continue
            span = joint.arguments(node)[2]
            installed = node.__dict__.get('_range_constraints', {}).get(name, ())
            if installed:
                sides, contributed_reads = _contributed_span(
                    root, bank, identifier, node, joint, span, installed,
                    authority)
                found.append((identifier, sides[0], sides[1], joint.unit))
                reads.update(contributed_reads)
                break
            if span is not None:
                sides = []
                for index, side in ((0, 'lower'), (1, 'upper')):
                    bound = span[index]
                    if isinstance(bound, Bound):
                        read_ids = _qualified_reads(
                            root, bank, bound, node, joint, side, identifier,
                            authority)
                        reads[(identifier,
                               'low' if side == 'lower' else 'high')] = \
                            read_ids
                        sides.append(_compiled_bound(
                            bound, identifier, node, joint, side, read_ids))
                    else:
                        sides.append(_compiled_bound(
                            bound, identifier, node, joint, side))
                found.append((identifier, sides[0], sides[1], joint.unit))
            break
    return tuple(found), reads


def _contributed_span(root, bank, identifier, node, joint, original, installed,
                      authority):
    """Intersect independently checked scopes into the existing wire shape.

    This path is entered only for a joint with installed constraints. The
    original declaration and every contribution retain their own bound reader;
    a tighter valid bound must not hide an invalid contribution.
    """
    from machinome.math import min as lesser, max as greater
    from machinome.motion.joints import Bound, JointRangeError

    contributions = ([(joint, original)] if original is not None else [])
    contributions.extend((record, record.span) for record in installed)
    sides, all_reads = [], {}
    for index, side in ((0, 'lower'), (1, 'upper')):
        combined, read_ids = None, []
        has_reads = False
        for reader, span in contributions:
            bound = span[index]
            if isinstance(bound, Bound):
                qualified = _qualified_reads(
                    root, bank, bound, node, reader, side, identifier, authority)
                has_reads = True
                for read_id in qualified:
                    if read_id == identifier:
                        raise UnsupportedLaw(f'{identifier}: constraint reads '
                                             'its OWN coordinate')
                    if read_id not in read_ids:
                        read_ids.append(read_id)
                compiled = _compiled_bound(
                    bound, identifier, node, reader, side, qualified)
            else:
                compiled = _compiled_bound(bound, identifier, node, reader, side)
            if compiled is not None:
                combined = (compiled if combined is None else
                            (greater if index == 0 else lesser)(combined, compiled))
        sides.append(combined)
        if has_reads:
            all_reads[(identifier, 'low' if index == 0 else 'high')] = tuple(read_ids)
    low, high = sides
    if isinstance(low, (int, float)) and isinstance(high, (int, float)) and low > high:
        raise JointRangeError(f'{identifier}: constraint intersection '
                              f'({low}, {high}) is empty')
    return tuple(sides), all_reads


def _qualified_reads(root, bank, bound, node, joint, side, identifier,
                     authority=_THE_RUN):
    """A `Bound`'s reads as the qualified ids the BANK keys by.

    A read that is not a bank entry -- a plain port, a derived
    coordinate -- is refused here, by joint and node identity: a bound
    reads the STATE, and a port is a calculation the enumeration
    recomputes from it.
    """
    def refuse(detail):
        raise UnsupportedLaw(
            f"{type(node).__name__}.{joint.name}: its {side} bound -- "
            f"the range of the coordinate '{identifier}' -- {detail}")

    found = []
    for end in joint.bound_reads(node, side):
        read_id, qualified = _qualified(root, end)
        if not qualified or read_id not in bank:
            refuse(f"reads '{read_id}', which {authority} does not bank. A "
                   f"bound reads the STATE -- a joint coordinate or a "
                   f"declared input -- and a plain port or a derived "
                   f"coordinate is a calculation the enumeration "
                   f"recomputes from it on every tick. Read the joint "
                   f"the port follows.")
        if read_id in found:
            refuse(f"reads '{read_id}' twice, so one value would take "
                   f"two positions of the expression. Name it once.")
        found.append(read_id)
    return tuple(found)


def _checked_bound_graph(root, refuse):
    """The ordinary vocabulary plus the one Bound-only contact operation."""
    from machinome.simulation.profile import ConvexProfile
    ordered = tuple(postorder([root]))
    parents = {}
    for item in ordered:
        for position, child in enumerate(item.children):
            parents.setdefault(child, []).append((item, position))
        if item.kind == 'raw':
            refuse(f'carries the text {item.text!r}, which the framework '
                   f'cannot evaluate.')
        if item.kind == 'call' and item.op == 'profileOverlap':
            if (len(item.children) != 8 or
                    any(child.kind != 'profile' or
                        not isinstance(child.value, ConvexProfile)
                        for child in item.children[:2])):
                refuse('calls profileOverlap without two valid profile '
                       'values and six scalar placement operands.')
            if any(child.kind == 'profile' for child in item.children[2:]):
                refuse('calls profileOverlap with a profile in a scalar operand.')
        elif item.kind == 'call' and item.op not in SYMBOLIC_BUILTINS:
            refuse(f'calls {item.op!r}, which is outside the symbolic '
                   f'vocabulary the run can evaluate.')
    for item in ordered:
        if item.kind == 'profile' and (not parents.get(item) or any(
                parent.kind != 'call' or parent.op != 'profileOverlap' or
                position not in (0, 1)
                for parent, position in parents[item])):
            refuse('carries a profile value outside the first two '
                   'profileOverlap operands, which only a running Bound '
                   'can evaluate.')


def _compiled_bound(bound, identifier, node, joint, side, read_ids=None):
    """One declared bound as the run reads it: `None`, a float, or an
    expression graph over `identifier` and whatever it reads."""
    from machinome.motion.joints import Bound

    def refuse(detail):
        raise UnsupportedLaw(
            f"{type(node).__name__}.{joint.name}: its {side} bound -- "
            f"the range of the coordinate '{identifier}' -- {detail}")

    if isinstance(bound, Bound):
        return _compiled_reading_bound(bound, identifier, read_ids, refuse)
    if bound is None:
        return None
    if isinstance(bound, bool):
        refuse(f'is {bound!r}, which is neither a number nor an expression.')
    if isinstance(bound, (int, float)):
        return float(bound)
    if not callable(bound):
        refuse(f'resolved to {bound!r}, which is neither a number nor a '
               f"callable of the joint's own coordinate.")
    try:
        returned = bound(symbol(identifier))
    except Exception as failure:
        refuse(f'cannot be applied to a symbol '
               f'({type(failure).__name__}: {failure}). A bound is an '
               f'expression over the joint\'s own coordinate: it is applied '
               f'once, to a token for that coordinate, and the graph it '
               f'builds is what the run evaluates at the start of every '
               f'tick. Write it with machinome.math, whose primitives are '
               f'symbolic.')
    if isinstance(returned, bool):
        refuse(f'returned {returned!r}, which is neither a number nor an '
               f'expression.')
    if isinstance(returned, (int, float)):
        return float(returned)
    if symbolic(returned) is None:
        refuse(f'returned {returned!r}, which is neither a number nor an '
               f"expression over the joint's own coordinate.")
    root = as_node(returned)
    _checked_bound_graph(root, refuse)
    names = free_names(root)
    if not names <= {identifier}:
        others = ', '.join(sorted(names - {identifier}))
        refuse(f'reads {others}, and a bound stated as a plain callable is '
               f"an expression over the joint's OWN coordinate alone. A "
               f'bound naming a second coordinate says what it reads: '
               f'Bound(expression, reads=(...)).')
    # A JUMP is admitted and needs no plan: a bound is EVALUATED at one
    # point per tick and never integrated, so `floor` means `floor` and
    # nothing is subtracted. That asymmetry with a law is the point -- a
    # law's jump would move a part, a bound's jump is the tooth pitch.
    return GraphValue(root)


def _compiled_reading_bound(bound, identifier, read_ids, refuse):
    """A `Bound` as one graph over the joint's own id and the ids it
    reads, applied once, in declared order.

    The same walk a one-argument bound takes -- raw text refused, calls
    outside the symbolic vocabulary refused -- with the free-name check
    widened from the own id alone to the own id and the reads. A JUMP is
    admitted and needs no plan, for the reason it is admitted there: a
    bound is EVALUATED at a point, never integrated.
    """
    tokens = [symbol(read_id) for read_id in read_ids]
    try:
        returned = bound.arguments(symbol(identifier), tokens)
    except Exception as failure:
        refuse(f'cannot be applied to symbols '
               f'({type(failure).__name__}: {failure}). A bound is an '
               f"expression over the joint's own coordinate and the "
               f'coordinates it reads: it is applied once, to a token for '
               f'each, own coordinate first and then each read in the '
               f'order reads= states them, and the graph it builds is what '
               f'the run evaluates along the tick. Write it with '
               f'machinome.math, whose primitives are symbolic.')
    if isinstance(returned, bool):
        refuse(f'returned {returned!r}, which is neither a number nor an '
               f'expression.')
    if isinstance(returned, (int, float)):
        # A Bound that declares a read and returns a NUMBER reads
        # nothing it declares. Refused here rather than carried as a
        # constraint with no expression to evaluate along the tick.
        refuse(f'declares reads=({", ".join(read_ids)}) and returns the '
               f'number {returned!r}, so it never reads what it declares. '
               f'A bound that reads other coordinates is an expression '
               f'over them; a bound that is a number is written as one.')
    if symbolic(returned) is None:
        refuse(f'returned {returned!r}, which is neither a number nor an '
               f'expression over the coordinates it was given.')
    root = as_node(returned)
    _checked_bound_graph(root, refuse)
    names = free_names(root)
    allowed = {identifier} | set(read_ids)
    if not names <= allowed:
        others = ', '.join(sorted(names - allowed))
        refuse(f'reads {others}, which is neither its own coordinate nor '
               f'one of the coordinates reads= names.')
    unused = [read_id for read_id in read_ids if read_id not in names]
    if unused:
        # The declaration says it reads what the expression does not: a
        # bound is applied to every read it names, and a read the
        # expression cannot see is a mistake in the model, not a
        # coordinate to sample along every tick for nothing.
        refuse(f'declares reads=({", ".join(read_ids)}) but its '
               f'expression never reads {", ".join(unused)}. A bound reads '
               f'every coordinate it names; drop the read, or use it.')
    return GraphValue(root)


def _units(root):
    """Every assembly of the linked tree with what its own rest render
    recorded: its relation records, the derived coordinates it solves and
    its wirings, in tree order."""
    from machinome.node.assembly import _rest_children

    found = []

    def visit(node, path):
        if getattr(node, '_states', None) is None:
            return
        records = node.__dict__.get('_relations', ())
        found.append((node, path, records,
                      _solved_formulas(node, records), _wirings(node)))
        for child in _rest_children(node):
            visit(child, path + (child.name,))

    visit(root, ())
    return found


def _qualified(root, end):
    """`end`'s qualified id and whether it IS one.

    The `<ClassName>.<name>` fallback names the node in a refusal; it is
    not unique across two instances of one class, which is why the flag
    travels with it.
    """
    from machinome.node.qualified import DriverIdError

    try:
        return driver_id(instance_path(end.node, root), end.name), True
    except DriverIdError:
        return f'{type(end.node).__name__}.{end.name}', False


def checked_expression(value, refuse, kind='a running law'):
    """`value`'s graph and its JUMP NODES, or the refusal naming what the
    framework cannot evaluate.

    The text-and-vocabulary walk, shared: raw text the framework cannot
    evaluate and a call outside the symbolic vocabulary are refused here
    for a running law and for a commit law alike, because the question
    "is this an expression over its sources" has one answer. What the
    two do with the jumps afterwards is where they differ -- a running
    law is planned and a commit law is evaluated at a point (OpenSpec
    change ``declare-the-state``, design section 7).
    """
    root = as_node(value)
    jumps = []
    for item in postorder([root]):
        if item.kind == 'profile':
            refuse('its expression carries a profile value, which is '
                   'symbolic only inside a running Bound.')
        if item.kind == 'raw':
            refuse(f'its expression carries the text {item.text!r}, which '
                   f'the framework cannot evaluate: {kind} is an '
                   f'expression over its sources.')
        if item.kind == 'call' and item.op not in SYMBOLIC_BUILTINS:
            refuse(f'its expression calls {item.op!r}, which is outside '
                   f'the symbolic vocabulary the framework can evaluate.')
        if _is_jump(item):
            jumps.append(item)
    return root, jumps


def _refuse_a_jump_in_a_side(root, jumps, refuse):
    """Refuse a planned graph that jumps inside a side of a conditional.

    A planned law or bound locates every jump of its graph on every piece
    of the path, so a jump in a side not chosen would still be located,
    and a level that is not a number there would refuse the tick: the
    side not chosen would count. Only the condition of a conditional is
    planned as its jump; a jump reachable from `root` only through one of
    its sides is refused, through the caller's own `refuse`. A conditional
    inside a condition is not inside a side, and is accepted.
    """
    if not jumps or not _holds_a_conditional(root):
        return
    outside, pending = set(), [root]
    while pending:
        node = pending.pop()
        if node in outside:
            continue
        outside.add(node)
        # Into a conditional's condition only: its sides are not walked.
        pending.extend(node.children[:1] if node.kind == 'when'
                       else node.children)
    for jump in jumps:
        if jump not in outside:
            text = str(GraphValue(jump))
            if len(text) > 120:
                text = text[:120] + '...'
            refuse(f'a side of a conditional jumps, at {jump.op} in '
                   f'{text}. A side of a conditional cannot itself jump in '
                   f'a planned law: every jump of the law is located on '
                   f'every piece of the path, so the side not chosen would '
                   f'still count. Move the jump out of the side, into the '
                   f'condition or around the conditional.')


def _plan_of(root, jumps):
    """The jump plan of a graph: the skeleton, and the jump nodes in the
    graph's postorder with their level quantities."""
    placeholders = {node: ExpressionNode(
        'name', text=f'${"q" if node.op == "%" else "j"}{index}')
        for index, node in enumerate(jumps)}
    skeleton = _skeleton(root, placeholders)
    planned = []
    for node in jumps:
        argument = _argument_graph(node, skeleton.replaced)
        planned.append(_Jump(node.op, placeholders[node].text,
                             GraphValue(argument),
                             _shape_of(argument)))
    return JumpPlan(GraphValue(skeleton.root), planned)


class _Rewritten:
    """A graph with every jump node replaced, and the replacement map
    the argument graphs are cut from."""

    __slots__ = ('root', 'replaced')

    def __init__(self, root, replaced):
        self.root = root
        self.replaced = replaced


def _skeleton(root, placeholders):
    """`root` with every jump node replaced by its branch placeholder --
    and every `%` node by `a - q * b`, which is what a fixed quotient
    leaves of it.

    Memoised BY NODE IDENTITY, because `postorder` visits each reachable
    identity once: a subgraph two consumers share stays ONE node with one
    branch, which is the sharing ADR-080 introduced surviving into the
    plan for free.
    """
    replaced = {}
    for node in postorder([root]):
        if node in placeholders:
            if node.op == '%':
                left = replaced.get(node.children[0], node.children[0])
                right = replaced.get(node.children[1], node.children[1])
                replaced[node] = ExpressionNode('binop', '-', (
                    left, ExpressionNode('binop', '*',
                                         (placeholders[node], right))))
            else:
                replaced[node] = placeholders[node]
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(
                    node.kind, node.op, children, node.text)
    return _Rewritten(replaced.get(root, root), replaced)


def _argument_graph(node, replaced):
    """`node`'s LEVEL QUANTITY -- the continuous quantity whose surfaces
    it crosses -- with the jump nodes INSIDE it already replaced."""
    parts = [replaced.get(child, child) for child in node.children]
    if node.kind == 'call':
        return parts[0]
    if node.op == '%':
        return ExpressionNode('binop', '/', (parts[0], parts[1]))
    return ExpressionNode('binop', '-', (parts[0], parts[1]))


def _shape_of(root):
    """`root`'s SHAPE in the sources along the path: `'constant'`,
    `'affine'`, `'kinked'` or `None`.

    Structural and computed once. Numbers, source names, branch
    placeholders (constants on a piece), unary minus, `+` and `-` of
    movable operands, `*` with a constant operand and `/` by one are
    AFFINE; a KINK -- `abs`, `min`, `max`, the continuous selections of
    `_KINK_CALLS` -- over movable operands is KINKED, and so is anything
    affine built over one. Anything else -- another call, a power, a
    product of two moving operands, a moving divisor -- is `None` and
    falls to the sampled search: correct, slower, and conservative,
    which is why `max(0, sin(x))` stays searched although one of its
    pieces is constant.

    An AFFINE quantity is solved from the two endpoint values of a
    piece; a KINKED one is solved on each sub-interval between its
    breakpoints (`_KinkCuts`), with no sampling and no new tolerance.
    """
    degree = {}
    for node in postorder([root]):
        degree[node] = _degree_of(node, degree)
    return degree[root]


def _joined(*parts):
    """An affine combination of movable operands is kinked exactly when
    one of them is."""
    return 'kinked' if 'kinked' in parts else 'affine'


def _degree_of(node, degree):
    if node.kind == 'num':
        return 'constant'
    if node.kind == 'name':
        # A branch placeholder is a constant on the piece being cut; a
        # source name is what moves along the path.
        return 'constant' if node.text.startswith('$') else 'affine'
    if not node.children:
        return None
    children = [degree[child] for child in node.children]
    if all(child == 'constant' for child in children):
        return 'constant'
    if node.kind == 'call':
        # A kink is the ONLY call that classifies, and it classifies by
        # its OPERANDS, never by its own node type: `max(0, sin(x))` is
        # a kink over a curved operand and stays unclassified.
        if node.op in _KINK_CALLS and all(child in _MOVABLE
                                          for child in children):
            return 'kinked'
        return None
    if node.kind == 'unary':
        return children[0] if children[0] in ('affine', 'kinked') else None
    if node.kind == 'when':
        # A conditional whose condition is a branch placeholder, constant
        # on the piece, is the side it chooses there: affine where both
        # sides are, kinked where either is.
        condition, something, otherwise = children
        if condition == 'constant' and something in _MOVABLE \
                and otherwise in _MOVABLE:
            return _joined(something, otherwise)
        return None
    if node.kind != 'binop':
        return None
    left, right = children
    moving = _MOVABLE
    if node.op in ('+', '-'):
        return _joined(left, right) if left in moving and right in moving \
            else None
    if node.op == '*':
        if left == 'constant' and right in moving:
            return _joined(right)
        if right == 'constant' and left in moving:
            return _joined(left)
        return None
    if node.op == '/':
        return _joined(left) if right == 'constant' and left in moving \
            else None
    return None


def _placeholder_prefix(names):
    r"""`_j`, lengthened by a leading underscore for as long as some
    published id matches `<prefix>\d+` -- exactly as the bindings pass
    lengthens `_b`."""
    prefix = '_j'
    while any(re.fullmatch(re.escape(prefix) + r'\d+', name)
              for name in names):
        prefix = '_' + prefix
    return prefix


def _published_plan(plan, placeholders):
    if plan is None:
        return None
    return {
        'skeleton': _renamed(plan.skeleton, placeholders),
        'jumps': [{'name': placeholders[jump.placeholder],
                   'primitive': jump.primitive,
                   'level': _renamed(jump.argument, placeholders),
                   'affine': jump.affine}
                  for jump in plan.jumps],
    }


def _renamed(graph, mapping):
    """`graph` with every branch placeholder replaced through `mapping`.

    The compiler names a placeholder `$j0` per plan, which is not a name
    in the published grammar at all; this is where it becomes one.
    """
    if graph is None:
        return None
    root = as_node(graph)
    replaced = {}
    for node in postorder([root]):
        if node.kind == 'name' and node.text in mapping:
            replaced[node] = ExpressionNode('name', text=mapping[node.text])
        elif node.children:
            children = tuple(replaced.get(child, child)
                             for child in node.children)
            if children != node.children:
                replaced[node] = ExpressionNode(
                    node.kind, node.op, children, node.text)
    return GraphValue(replaced.get(root, root))


def _snapshots(root):
    from machinome.node.assembly import _rest_children

    found = []

    def visit(node):
        if getattr(node, '_states', None) is None:
            return
        found.append((node, dict(node._states)))
        for child in _rest_children(node):
            visit(child)

    visit(root)
    return found


def _restore(snapshots, root):
    from machinome.node.qualified import declared_drivers_of

    complete = True
    for node, states in snapshots:
        node._states.clear()
        node._states.update(states)
        if any(name not in states
               for name in declared_drivers_of(type(node))):
            complete = False
    if complete and getattr(root, '_states', None) is not None:
        # Re-render under the restored snapshot: an operation holds the
        # value its render computed, so nothing else would drop the
        # numbers the rest render just put there. A snapshot with holes
        # could not have been rendered before this either.
        root.render()
