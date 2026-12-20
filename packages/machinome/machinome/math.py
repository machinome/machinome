# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The expression vocabulary of machinome's expression language: one
semantics, three faces.

Everything here computes under BOTH of AssemblyNode.time's two faces,
and under the declarative parameter algebra as well:

- numeric, under set_keyframe() (tests, keyframe renders): self.time
  is a plain float, and these functions compute with Python's stdlib
  math -- in DEGREES, matching the expression language (sin(90) == 1.0,
  asin(0.5) == 30.0, atan2 returns degrees).

- symbolic, in the viewer/build path: time and drivers carry native
  shared graphs, the core's own type
  (`machinome.expression_graph.GraphValue`). These functions return call
  nodes over operand references, never expanded text. A value a modelling
  library built is symbolic too when an installed node package adopts it
  (`machinome.expression_graph.register_adopter`). Publication emits the
  existing degree-in/degree-out scalar vocabulary, so the symbolic and
  numeric computations are the same function deferred.

- declarative, in a node class body: an argument is a declared
  parameter token or a formula over them, and the result is a formula
  carrying this function's dimension rule, evaluated numerically -- by
  the numeric face above -- when the node is constructed.

Only used for genuinely non-linear kinematics; a linear expression in
self.time (e.g. `720.0 * self.time`) already survives symbolically
through the graph facade's operator overloads and needs none of this.

Two layers, and the distinction between them matters:

PRIMITIVES are the functions the module emits as a call of the language --
the degree trigonometry, `sqrt`, and the six direct builtins `abs`,
`floor`, `ceil`, `sign`, `min` and `max`. Each carries its own
dimension rule in `machinome.parameters.function_formula`. Every name
one may emit is in SYMBOLIC_BUILTINS below, and `_symbolic_call`
refuses any other, so the parity corpus's coverage check has one list
to read and nobody keeps a second.

COMPOSITIONS -- `clamp`, `clamp01`, `ramp`, `lerp`, `wrap`,
`piecewise`, `bump` and the vector helpers -- are built out of the
primitives and ordinary arithmetic, and carry NO dimension rule.
That is deliberate: a rule would give each of them two definitions,
and the declared face would stop being the same function as the other
two. Their dimension behaviour is a consequence of the primitives'
rules plus the algebra's own. One consequence worth knowing:
`clamp01(a_length)` and `max(a_length, 0.0)` raise, because a plain
number is dimensionless -- the same refusal `a_length + 1` gives.

What is deliberately absent, and why:

- `round`. The language's native evaluators round a half away from
  zero, JavaScript's Math.round rounds a half toward +infinity, and
  Python rounds a half to even. Three runtimes, three answers, on a
  value a timeline lands on constantly. `floor(x + 0.5)` is the half-up
  all three agree on.

- `mod`. The language has no mod() function -- it spells the operation
  as the `%` operator -- and Python's `%` takes the sign of the divisor
  where the language's and JavaScript's take the sign of the dividend.
  `wrap` is built on `ceil` instead, which every runtime agrees on.

These names deliberately shadow Python builtins in a module that
imports them (`from machinome.math import floor, min, max`), exactly
as `from math import floor` does. The builtins this module needs
itself are bound privately below, before anything shadows them.
"""

import math as _math
import numbers as _numbers
import sys as _sys

from machinome.expression_graph import (ExpressionNode, GraphValue, as_node,
                                        call as expression_call, symbolic)

from machinome.parameters import (Declaration, DimensionError, Expression,
                                  function_formula)

# The builtins this module shadows, kept before the shadowing so its
# own numeric faces can still reach them (`abs` calling `abs` would
# otherwise recurse).
_abs = abs
_min = min
_max = max

#: The plain numbers: never symbolic, decided without consulting an
#: adopter.
_NUMBERS = frozenset((int, float))


#: Every builtin of the language this module may emit as a call. It is the
#: one inventory: `_symbolic_call` refuses a name absent from it, and the
#: parity corpus's coverage check reads it rather than keeping a list of
#: its own, so a new symbolic function cannot reach a published document
#: without a fixture case behind it (ADR-022).
SYMBOLIC_BUILTINS = (
    'sin', 'cos', 'tan',
    'asin', 'acos', 'atan', 'atan2',
    'sqrt',
    'abs', 'floor', 'ceil', 'sign', 'min', 'max',
)


def _is_symbolic(value):
    """The core's own symbolic value, or a value an installed node package
    adopts (`machinome.expression_graph.symbolic`).

    A plain number is decided first and never consults an adopter; nor
    does a declared quantity or formula, which is the third face and never
    a value a modelling library built. A bare graph node is not an operand
    of this vocabulary.
    """
    if isinstance(value, GraphValue):
        return True
    if value.__class__ in _NUMBERS or isinstance(value,
                                                 (ExpressionNode, Expression)):
        return False
    return symbolic(value) is not None


def _is_formula(value):
    """A declared quantity or a formula over them: the third face.

    Under the declarative node API a class body derives parameters
    through these same names (windmill's gear layer takes an `atan`, a
    `sqrt` and a `cos`), and the result is a formula carrying the
    function's dimension rule, evaluated numerically -- through the
    numeric branch below -- when the node is constructed.

    The parameter layer is imported at module scope: it reaches nothing
    else in the framework, so naming it costs this module nothing on any
    path. It used to be imported on use, when the algebra lived inside
    the node package and reaching it dragged that package in.

    A number or a symbolic value is never an `Expression`, so the one
    test answers for both without asking whether the value is symbolic.
    """
    return isinstance(value, Expression)


def _describe(value):
    """How an operand reads in an error."""
    if isinstance(value, GraphValue):
        return repr(value)
    if _is_symbolic(value):
        return str(value)[:200]
    name = getattr(value, '_name', None)
    if name:
        return f'{type(value).__name__} {name!r}'
    return f'{type(value).__name__} {value!r}'


def _face(name, *args):
    """Which of the three faces a call takes.

    A call mixing a symbolic value with a declared parameter has no
    answer: a formula evaluates against an instance's bound values, and
    there is no instance at the moment an expression is serialized
    symbolically. Left alone it would render the declaration's repr()
    into the published expression string -- `atan2($t, <Length ? =
    3.0>)` -- which the viewer would then be asked to parse. Nothing a
    correct model does reaches here: a declared parameter read through
    `self` is a plain number by the time any render() runs.
    """
    symbolic = [arg for arg in args if _is_symbolic(arg)]
    formulas = [arg for arg in args if _is_formula(arg)]
    if symbolic and formulas:
        raise TypeError(
            f"{name}({_describe(symbolic[0])}, ...): cannot combine the "
            f"symbolic value {_describe(symbolic[0])} with the declaration "
            f"{_describe(formulas[0])}. A declared parameter is resolved to "
            f"a number when its node is constructed, so it never meets "
            f"animation time or a driver; read it as an attribute of the "
            f"node instead.")
    if symbolic:
        return 'symbolic'
    if formulas:
        return 'formula'
    return 'numeric'


def _symbolic_call(name, *args):
    if name not in SYMBOLIC_BUILTINS:
        raise ValueError(
            f"{name!r} is not in SYMBOLIC_BUILTINS, so it cannot be emitted: "
            f"every name this module puts on the wire is listed there, and "
            f"the parity corpus reads that list to know what it must cover.")
    return expression_call(name, *args)


def _formula(name, numeric, *args):
    return function_formula(name, numeric, *args)


##############################################
# Primitives: the degree trigonometry


def sin(x):
    """sin of an angle in DEGREES."""
    face = _face('sin', x)
    if face == 'symbolic':
        return _symbolic_call('sin', x)
    if face == 'formula':
        return _formula('sin', sin, x)
    return _math.sin(_math.radians(x))


def cos(x):
    """cos of an angle in DEGREES."""
    face = _face('cos', x)
    if face == 'symbolic':
        return _symbolic_call('cos', x)
    if face == 'formula':
        return _formula('cos', cos, x)
    return _math.cos(_math.radians(x))


def tan(x):
    """tan of an angle in DEGREES."""
    face = _face('tan', x)
    if face == 'symbolic':
        return _symbolic_call('tan', x)
    if face == 'formula':
        return _formula('tan', tan, x)
    return _math.tan(_math.radians(x))


def asin(x):
    """arcsine, returned in DEGREES."""
    face = _face('asin', x)
    if face == 'symbolic':
        return _symbolic_call('asin', x)
    if face == 'formula':
        return _formula('asin', asin, x)
    return _math.degrees(_math.asin(x))


def acos(x):
    """arccosine, returned in DEGREES."""
    face = _face('acos', x)
    if face == 'symbolic':
        return _symbolic_call('acos', x)
    if face == 'formula':
        return _formula('acos', acos, x)
    return _math.degrees(_math.acos(x))


def atan(x):
    """arctangent, returned in DEGREES."""
    face = _face('atan', x)
    if face == 'symbolic':
        return _symbolic_call('atan', x)
    if face == 'formula':
        return _formula('atan', atan, x)
    return _math.degrees(_math.atan(x))


def atan2(y, x):
    """Two-argument arctangent, returned in DEGREES."""
    face = _face('atan2', y, x)
    if face == 'symbolic':
        return _symbolic_call('atan2', y, x)
    if face == 'formula':
        return _formula('atan2', atan2, y, x)
    return _math.degrees(_math.atan2(y, x))


def sqrt(x):
    """Square root (no degree semantics to speak of)."""
    face = _face('sqrt', x)
    if face == 'symbolic':
        return _symbolic_call('sqrt', x)
    if face == 'formula':
        return _formula('sqrt', sqrt, x)
    return _math.sqrt(x)


##############################################
# Primitives: the direct builtins
#
# Each is a name the language and JavaScript's Math both carry, with the
# same semantics on every input a model can produce -- which is why
# four projects never needed the `sqrt(x * x)` clamp kit they wrote,
# and four clock models never needed to import a modelling library's
# private constant type to emit `floor`.


def abs(x):
    """Absolute value; keeps its argument's dimension."""
    face = _face('abs', x)
    if face == 'symbolic':
        return _symbolic_call('abs', x)
    if face == 'formula':
        return _formula('abs', abs, x)
    return _abs(x)


def floor(x):
    """The greatest whole number at or below `x` (-3 for -2.5, in every
    runtime). Dimensionless: a whole number bears no dimension, so the
    whole number of steps in a length is `floor(length / step)`."""
    face = _face('floor', x)
    if face == 'symbolic':
        return _symbolic_call('floor', x)
    if face == 'formula':
        return _formula('floor', floor, x)
    return _math.floor(x)


def ceil(x):
    """The least whole number at or above `x` (-2 for -2.5)."""
    face = _face('ceil', x)
    if face == 'symbolic':
        return _symbolic_call('ceil', x)
    if face == 'formula':
        return _formula('ceil', ceil, x)
    return _math.ceil(x)


def sign(x):
    """-1, 0 or 1: which side of zero `x` is on, with no branch."""
    face = _face('sign', x)
    if face == 'symbolic':
        return _symbolic_call('sign', x)
    if face == 'formula':
        return _formula('sign', sign, x)
    return (x > 0) - (x < 0)


def min(a, b):
    """The smaller of two values.

    Exactly two arguments: the language's native min accepts a vector or a
    varying number of arguments depending on version and JavaScript's is
    variadic, so two is the arity every runtime agrees on. A three-way
    minimum is `min(min(a, b), c)`.
    """
    face = _face('min', a, b)
    if face == 'symbolic':
        return _symbolic_call('min', a, b)
    if face == 'formula':
        return _formula('min', min, a, b)
    return _min(a, b)


def max(a, b):
    """The larger of two values; exactly two arguments, as `min`."""
    face = _face('max', a, b)
    if face == 'symbolic':
        return _symbolic_call('max', a, b)
    if face == 'formula':
        return _formula('max', max, a, b)
    return _max(a, b)


##############################################
# Compositions
#
# No dimension rule of their own, and exactly one definition each: the
# declared face is the same composition the numeric and symbolic ones
# are, so a change here cannot make the three disagree.


def clamp(x, low, high):
    """`x` held between `low` and `high`."""
    return min(max(x, low), high)


def clamp01(x):
    """`x` held between 0 and 1. Four projects wrote this as
    `(|x| - |x - 1| + 1) / 2` over `sqrt(x * x)`, for a `min`/`max` the
    viewer's evaluator and the language's native one both had all
    along."""
    return clamp(x, 0.0, 1.0)


def ramp(x, start, end):
    """How far `x` has travelled from `start` to `end`, held in [0, 1]:
    0 at and before `start`, 1 at and after `end`."""
    if (not _is_symbolic(start) and not _is_formula(start)
            and not _is_symbolic(end) and not _is_formula(end)
            and start == end):
        raise ValueError(
            f"ramp(x, {start!r}, {end!r}): the two ends are the same value, "
            f"so the ramp has no width to travel over.")
    return clamp01((x - start) / (end - start))


def lerp(a, b, u):
    """`a` at u=0, `b` at u=1, straight through -- and beyond, since
    this does NOT clamp. `ramp` and `piecewise` are the clamped ones."""
    return a + (b - a) * u


def wrap(value, period=360.0):
    """`value` folded into (-period/2, period/2]: wrap(180) == 180,
    wrap(181) == -179, wrap(-180) == 180.

    Built on `ceil`, not on a modulo: the language has no mod() function,
    and Python's `%` takes the sign of the divisor where the language's
    and JavaScript's `%` take the sign of the dividend.
    """
    if not _is_symbolic(period) and not _is_formula(period):
        # `isinstance(True, int)` is True, and a period of True would
        # silently fold everything into (-0.5, 0.5].
        if (isinstance(period, bool)
                or not isinstance(period, (int, float))
                or period <= 0):
            raise ValueError(
                f"wrap(value, {period!r}): a period is a positive number of "
                f"units per turn.")
    return value - period * ceil((value - period / 2) / period)


def piecewise(x, points):
    """Linear interpolation through (x, y) waypoints, held flat at the
    first y below the first waypoint and at the last y above the last.

    A sum of clamped ramps, so it has no branch and is exact at every
    waypoint. Its cost is length: n waypoints put n - 1 clamp terms on
    the wire.

    The waypoints' x COORDINATES are plain numbers in strictly
    increasing order: they are the breakpoints, so the shape of the
    expression depends on them and they are authored data, never a
    driver expression. `x` itself and the waypoints' y values may each
    be symbolic or a declared formula, and compose as any other operand
    does.
    """
    points = list(points)
    if len(points) < 2:
        raise ValueError(
            f"piecewise(x, points): {len(points)} waypoint(s) given, and a "
            f"path needs at least two to interpolate between.")
    for (xa, _), (xb, _) in zip(points, points[1:]):
        if not isinstance(xa, (int, float)) or not isinstance(xb, (int, float)):
            raise ValueError(
                f"piecewise(x, points): waypoint positions are plain "
                f"numbers, got {xa!r} and {xb!r}.")
        if xb <= xa:
            raise ValueError(
                f"piecewise(x, points): the waypoints at {xa!r} and {xb!r} "
                f"do not increase, so the path doubles back or has no width "
                f"there.")
    result = points[0][1]
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        result = result + (yb - ya) * clamp01((x - xa) / (xb - xa))
    return result


def bump(u):
    """A smooth 0-1-0 pulse over u in [0, 1], zero outside: 16p^2(1-p)^2
    over p = clamp01(u). Zero slope at each end, exactly 1 at u = 0.5.

    A polynomial rather than `sin(180 * clamp01(u))^2`, because `sin`
    requires an Angle and a pulse's argument is dimensionless -- the
    trigonometric form has no declared face at all. A project wanting
    that exact curve writes the `sin` out; this one is a pulse, and
    exact rational arithmetic every runtime agrees on with no
    transcendental call.
    """
    p = clamp01(u)
    return 16 * p * p * (1 - p) * (1 - p)


##############################################
# Choosing
#
# `when` is the one conditional of the language. Unlike every function
# above it is not a call on the wire: it is published as the language's
# own `(C ? A : B)`, which the language's native evaluators and the viewer
# evaluate lazily, so it is not in SYMBOLIC_BUILTINS.

#: The comparisons a published condition is made of: a condition that is
#: one is published as it is, any other as `(c != 0)`, so every runtime
#: reads its truth identically (JavaScript calls a NaN false where Python
#: and the language's native evaluators call it true; all agree on every
#: comparison).
_COMPARISONS = ('<', '<=', '>', '>=', '==', '!=')

#: The kinds `when` chooses between beyond the two this module knows
#: itself (scalars and declared quantities), as `(test, choose)` pairs
#: consulted in order. `test(something, otherwise)` answers whether the
#: pair is of its kind, raising for a member of its kind that is
#: malformed; `choose(condition, something, otherwise)` builds the choice
#: under a symbolic `condition`. A kind is registered by the module that
#: defines it, when that module is imported (`_register_chooser`): a value
#: of the kind cannot exist before, so this module never names the kind.
#: Private: no interface of machinome, and documented here only.
_CHOOSERS = []


def _register_chooser(test, choose):
    """Add one kind `when` chooses between (see `_CHOOSERS`)."""
    _CHOOSERS.append((test, choose))


def _is_plain(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_scalar(value):
    return _is_plain(value) or (not isinstance(value, bool)
                                and _is_symbolic(value))


def _choose_scalars(condition, something, otherwise):
    node = symbolic(condition)
    if not (node.kind == 'binop' and node.op in _COMPARISONS):
        node = ExpressionNode('binop', '!=',
                              (node, ExpressionNode('num', text='0')))
    return GraphValue(ExpressionNode(
        'when', '?', (node, as_node(something), as_node(otherwise))))


def _choose_declarations(condition, something, otherwise):
    # `_face`'s own refusal: a declaration never meets time or a driver.
    _face('when', condition, something, otherwise)


def _dimension(value):
    return value.dimension if isinstance(value, Expression) else {}


def _equal_dimensions(something, otherwise):
    """The rule a sum applies to its two terms: equal dimensions, or either
    unchecked."""
    first, second = _dimension(something), _dimension(otherwise)
    if first is None or second is None:
        return
    if ({axis: power for axis, power in first.items() if power}
            == {axis: power for axis, power in second.items() if power}):
        return

    def reads(value):
        return (value.describe_dimension() if isinstance(value, Expression)
                else 'dimensionless')
    raise DimensionError(
        f'when(condition, {_describe(something)}, {_describe(otherwise)}): '
        f'{_describe(something)} is {reads(something)} and '
        f'{_describe(otherwise)} is {reads(otherwise)}. The two values of a '
        f'choice need equal dimensions, as the two terms of a sum do.')


def _chooser(something, otherwise):
    """How the pair is chosen between, or the refusal naming both."""
    if _is_scalar(something) and _is_scalar(otherwise):
        return _choose_scalars
    if ((_is_formula(something) or _is_plain(something))
            and (_is_formula(otherwise) or _is_plain(otherwise))):
        _equal_dimensions(something, otherwise)
        return _choose_declarations
    if (isinstance(something, str) or isinstance(otherwise, str)) \
            and 'machinome.color' not in _sys.modules:
        # A colour is a string, which exists without the module that
        # registers the colour kind: import it on the first string met,
        # and only then.
        import machinome.color  # noqa: F401
    for test, choose in _CHOOSERS:
        if test(something, otherwise):
            return choose
    raise TypeError(
        f'when(condition, {_describe(something)}, {_describe(otherwise)}): '
        f'the two values are not of one kind. when chooses between two '
        f'numbers or symbolic values, two declared quantities of one '
        f'dimension, two #RRGGBB colours, or two materials of one kind '
        f"(two Materials, or two SurfaceMaterials such as Color('#…')); "
        f'a bool is written 1 or 0.')


def _decided(condition):
    """True or False for a condition decided now; None for a symbolic one,
    whose truth is never asked."""
    if isinstance(condition, Declaration):
        # The refusal a declaration already gives when asked its truth:
        # a condition on it belongs where it is a value.
        bool(condition)
    if isinstance(condition, Expression):
        condition._compare(condition)
    if isinstance(condition, _numbers.Real):
        return condition != 0
    if symbolic(condition) is not None:
        return None
    raise TypeError(
        f'when({_describe(condition)}, ...): a condition is a bool, a real '
        f'number or a symbolic value, true when it is not zero.')


def when(condition, something, otherwise, /):
    """`something` where `condition` is not zero, `otherwise` where it is.

    The three parameters are positional only: ``when(lift >= 1, -TRAVEL,
    x)``. A condition is true when it is not zero, so a NaN or an infinity
    chooses `something`. A bool or a real number decides at once and the
    chosen value is returned itself; a symbolic condition (animation time,
    a driver, a port value, anything built on them) returns a symbolic
    value that chooses when it is evaluated, and its truth is never asked.
    A declared parameter or formula is not a condition: a condition on a
    declaration belongs where it is a value.

    The two values are of one kind, checked whatever the condition is:

    - two scalars: plain numbers (not bools) or symbolic values, mixed;
    - two declared quantities or formulas, or one and a plain number, of
      equal dimensions or either unchecked, as the terms of a sum; chosen
      with a plain condition only, since a declaration never meets time or
      a driver;
    - two six-digit ``#RRGGBB`` colours, whose choice a node's ``color``
      accepts: the chosen string, or under a symbolic condition the
      two-colour choice of state-selected colour. A colour string is
      deprecated, and warns once at the line calling ``when``;
    - two materials of one kind from ``machinome.material``: two
      ``SurfaceMaterial``\\ s, ``Color`` included, whose choice a node's
      ``color`` accepts; or two ``Material``\\ s, with a plain condition
      only, since a part's material does not change with its state.

    Anything else, two kinds, a bool, a sequence or ``None``, is refused
    with ``TypeError``; a dimension mismatch with ``DimensionError``; a
    colour that is not six-digit hex with ``ValueError``.

    Published, the choice is the language's own conditional, ``(C ? A :
    B)``, with ``C`` always a comparison (``(c != 0)`` for a condition that
    is not one), in a document of format 15. Wherever a symbolic value is
    evaluated -- by the framework, by the running and clocked engines,
    by the browser viewer and by the language's native evaluators -- only
    the chosen side counts: a side not chosen that divides by zero or takes
    the root of a negative raises nothing and puts no NaN in the result.
    Called with plain numbers, Python computes both arguments before
    ``when`` receives them, as for any function, so
    ``when(x > 0, sqrt(x), 0)`` raises for a negative number ``x`` as
    ``sqrt(x)`` does. That includes a model's own code wherever the
    framework runs it on numbers: a model posed at its drivers' values, and
    a machine's laws and bounds at its starting state when its simulation
    is built.

    It chooses between values. It does not choose which parts exist or
    what shape they have. In a running law, a ``Follow`` envelope or a
    clocked bound, a side that itself jumps (a comparison, ``floor``,
    ``ceil``, ``sign``, ``%`` or another ``when``) is refused when the
    machine is built; a running machine's declared range bound admits one,
    as it admits any jump.
    """
    choose = _chooser(something, otherwise)
    decided = _decided(condition)
    if decided is not None:
        return something if decided else otherwise
    return choose(condition, something, otherwise)


##############################################
# Vector helpers
#
# Composition over the scalar functions above and nothing else, so a
# symbolic component or a declared formula rides through untouched --
# which is what the projects' own copies could not do, two of them
# having been written against Python's stdlib and so numeric-only.
# Angles are degrees, positive counter-clockwise, as everywhere else.


def polar(radius, angle):
    """The point at `radius` on the ray `angle` about the origin."""
    return (radius * cos(angle), radius * sin(angle))


#: The default centre of `turn`, recognised by identity so a turn about
#: the origin builds no subtraction at all -- which keeps the expression
#: short on the wire, and keeps a turn of a declared Length from meeting
#: a bare dimensionless 0.0.
_ORIGIN = (0.0, 0.0)


def turn(point, angle, about=_ORIGIN):
    """A 2D `point` turned by `angle` about the centre `about`."""
    c, s = cos(angle), sin(angle)
    if about is _ORIGIN:
        return (point[0] * c - point[1] * s,
                point[0] * s + point[1] * c)
    dx = point[0] - about[0]
    dy = point[1] - about[1]
    return (about[0] + dx * c - dy * s,
            about[1] + dx * s + dy * c)


def rotate_x(point, angle):
    """A 3D `point` turned by `angle` about the X axis, right-handed."""
    c, s = cos(angle), sin(angle)
    return (point[0],
            point[1] * c - point[2] * s,
            point[1] * s + point[2] * c)


def rotate_y(point, angle):
    """A 3D `point` turned by `angle` about the Y axis, right-handed."""
    c, s = cos(angle), sin(angle)
    return (point[0] * c + point[2] * s,
            point[1],
            point[2] * c - point[0] * s)


def rotate_z(point, angle):
    """A 3D `point` turned by `angle` about the Z axis, right-handed."""
    c, s = cos(angle), sin(angle)
    return (point[0] * c - point[1] * s,
            point[0] * s + point[1] * c,
            point[2])


__all__ = [
    'SYMBOLIC_BUILTINS',
    'sin', 'cos', 'tan',
    'asin', 'acos', 'atan', 'atan2',
    'sqrt',
    'abs', 'floor', 'ceil', 'sign', 'min', 'max',
    'clamp', 'clamp01', 'ramp', 'lerp', 'wrap', 'piecewise', 'bump',
    'when',
    'polar', 'turn', 'rotate_x', 'rotate_y', 'rotate_z',
]
