# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The framework's symbolic value and its native, immutable graph:
machinome's expression language. No modelling backend or global arena.

`ExpressionNode` is one operation of a shared graph; `GraphValue` is the
value a project composes -- animation time, a driver read, a port value,
everything `machinome.math` returns for them -- a handle on one node. It
is the core's own type: it derives from no backend class, defines every
operator it supports, and refuses to be asked for its truth with
`SymbolicTruthError`. Its text, `str()`, is the language's compact closed
scalar (`machinome.core.expressions.closed_expression`): degrees, `let`
closures for sharing, the builtins `machinome.math.SYMBOLIC_BUILTINS`
lists. The viewer
evaluates it, and it is the standalone serialization.

A value a modelling library built is an expression only when an installed
node package adopts it: the package registers an adopter
(`register_adopter`), which `symbolic` asks after the core's own types. With
no adopter for it, a foreign value is not an expression.

Values own their reachable operands. Identity hashing is intentional:
structural interning is the document compiler's job, and must never
recursively hash a DAG.
"""

from dataclasses import dataclass, replace


@dataclass(frozen=True, eq=False, slots=True, repr=False, weakref_slot=True)
class ExpressionNode:
    kind: str
    op: str = ''
    children: tuple = ()
    text: str = ''
    value: object = None

    def __repr__(self):
        detail = self.text if self.kind in ('name', 'num', 'raw') else self.op
        return f'<ExpressionNode {self.kind} {detail[:80]!r}>'


def postorder(roots, seen=None):
    """Visit each reachable identity once, operands before their consumers.

    `seen`, where a caller walks one graph in several calls, holds the
    nodes already visited: none of them is visited again, and every node
    this call visits is added to it.
    """
    if seen is None:
        seen = set()
    for root in roots:
        stack = [(root, False)]
        while stack:
            node, ready = stack.pop()
            if node in seen:
                continue
            if ready:
                seen.add(node)
                yield node
            else:
                stack.append((node, True))
                stack.extend((child, False) for child in reversed(node.children))


def free_names(node):
    return {item.text for item in postorder([node]) if item.kind == 'name'}


def floored_remainders(roots):
    """`roots` with each remainder written as the one the model's own Python
    takes when the simulation calls it with numbers.

    A law, a `render()` and a commit are called, and Python's `%` takes the
    sign of the DIVISOR. A document's takes the sign of the DIVIDEND, in
    `evaluate` (`math.fmod`) and in the viewer (JavaScript's own), so a graph
    published as written would not say what was computed. CPython's
    `float_rem` is `fmod`, which is exact, and one addition of the divisor
    where the signs differ: `r` being the document's remainder,

        r + b * ((r != 0) * ((r < 0) != (b < 0)))

    and, for a number `b`, `r + b * (r < 0)`, or `r + b * (r > 0)` below
    zero. The one divergence is the SIGN of a zero result, which compares
    equal as a number in both runtimes.

    For what the simulation CALLS and nothing else: a chain, a bound and a
    constraint level are evaluated as graphs, so their `%` as written
    already says what the engine computed. A node several roots share is
    written once, and a graph without a remainder is returned as it is.
    """
    def binop(op, left, right):
        return ExpressionNode('binop', op, (left, right))

    zero = ExpressionNode('num', text='0.0')
    replaced = {}
    for node in postorder(roots):
        children = tuple(replaced.get(child, child) for child in node.children)
        if node.kind == 'binop' and node.op == '%':
            left, right = children
            remainder = binop('%', left, right)
            divisor = float(right.text) if right.kind == 'num' else 0.0
            if divisor:
                apart = binop('<' if divisor > 0 else '>', remainder, zero)
            else:
                apart = binop('*', binop('!=', remainder, zero),
                              binop('!=', binop('<', remainder, zero),
                                    binop('<', right, zero)))
            replaced[node] = binop('+', remainder, binop('*', right, apart))
        elif children != node.children:
            replaced[node] = replace(node, children=children)
    return [replaced.get(root, root) for root in roots]


class SymbolicTruthError(Exception):
    """A symbolic value was asked for its truth.

    An `Exception` and deliberately not a `TypeError`, as SolidPython's
    refusal was: a framework `except TypeError` around a truth test must
    not turn this refusal into a silent branch.
    """

    def __init__(self, value):
        super().__init__(
            f'{value!r} is symbolic: its truth depends on animation time or '
            f'a driver, which have no value until they are bound, so it '
            f'cannot steer `if`, `and`, `or` or `not`. Choose between two '
            f'values with machinome.math.when(condition, something, '
            f'otherwise), compose it with machinome.math (min, max, clamp, '
            f'sign), or bind the drivers first.')


class _Held:
    """A failure an evaluation holds instead of a value: the operation at
    postorder position `index` raised `failure`. Only a graph holding a
    conditional is evaluated this way (`GraphValue.evaluate`), so that a
    side not chosen raises nothing; whatever consumes a held failure holds
    it in turn, the earliest in postorder where it meets several, and the
    root raises the one it holds."""

    __slots__ = ('failure', 'index')

    def __init__(self, failure, index):
        self.failure = failure
        self.index = index


#: What an operation may raise and still be held: a division by zero, an
#: overflow, a math domain error, an input no binding resolves. Anything
#: else is a defect and raises where it happens.
_HELD_FAILURES = (ArithmeticError, ValueError)


def _holds_a_conditional(node):
    """Whether the graph under `node` holds a conditional, `(C ? A : B)`."""
    return any(item.kind == 'when' for item in postorder([node]))


def _earliest(values):
    """The earliest held failure among `values`, or None."""
    held = None
    for value in values:
        if type(value) is _Held and (held is None or value.index < held.index):
            held = value
    return held


#: The plain numbers, decided before any other test: the numeric face pays
#: one membership test and never consults an adopter.
_NUMBERS = frozenset((int, float))

#: The adopters node packages registered, in registration order: each takes
#: a value and returns its graph node, or None when the value is not its.
_ADOPTERS = ()


def register_adopter(adopt):
    """Have `symbolic` ask `adopt(value)` of a value that is not the core's
    own: a node package's reading of the values its modelling library
    builds as graph nodes. Idempotent: an adopter already registered, by
    identity, is not registered again."""
    global _ADOPTERS
    if any(registered is adopt for registered in _ADOPTERS):
        return
    _ADOPTERS = _ADOPTERS + (adopt,)


def symbolic(value):
    """The graph node of `value` when it is symbolic, else None.

    A `GraphValue` is its node and an `ExpressionNode` itself; a plain
    `int` or `float` is never symbolic; anything else is symbolic only when
    a registered adopter adopts it (`register_adopter`), the first that
    answers, in registration order.
    """
    if value.__class__ in _NUMBERS:
        return None
    if isinstance(value, GraphValue):
        return value._expression_node
    if isinstance(value, ExpressionNode):
        return value
    for adopt in _ADOPTERS:
        node = adopt(value)
        if node is not None:
            return node
    return None


def as_node(value):
    """`value` as a graph node: its own when it is symbolic, otherwise a
    number node of its text."""
    if isinstance(value, GraphValue):
        return value._expression_node
    node = symbolic(value)
    if node is None:
        return ExpressionNode('num', text=str(value))
    return node


class GraphValue:
    """A symbolic value: a handle on one immutable `ExpressionNode`.

    Arithmetic and comparison with a number or another symbolic value
    build a new node, in the written operand order; `**` is published as
    `^`. Unhashable (it defines `__eq__`), not iterable, and `+value` is a
    `TypeError`.
    """

    def __init__(self, node):
        self._expression_node = node
        self._evaluation_order = None

    @property
    def value(self):
        return str(self)

    def __str__(self):
        from machinome.core.expressions import closed_expression
        return closed_expression(self._expression_node)

    def __repr__(self):
        return repr(self._expression_node)

    def __bool__(self):
        raise SymbolicTruthError(self)

    def __float__(self):
        return float(self.evaluate({}))

    def evaluate(self, inputs):
        """Resolve a restored scalar with explicit inputs, never implicit time.

        Normal poses still rerun the author's law with numbers. This small
        iterative evaluator is for expression/operation round-trips only.
        """
        import math
        import operator
        from machinome import math as degree_math
        operators = {'+': operator.add, '-': operator.sub, '*': operator.mul,
                     '/': operator.truediv, '%': math.fmod, '^': operator.pow,
                     '<': operator.lt, '<=': operator.le, '>': operator.gt,
                     '>=': operator.ge, '==': operator.eq, '!=': operator.ne}
        # The DAG is immutable: only the input values change between calls.
        # Keep its order and child positions on this value, not in a
        # process-wide registry that would retain discarded machines.
        # Compile structure without evaluating an operation: an earlier
        # input/arithmetic error must still precede a later invalid node.
        if self._evaluation_order is None:
            ordered = tuple(postorder([self._expression_node]))
            positions = {node: index for index, node in enumerate(ordered)}
            self._evaluation_order = tuple(
                (node, tuple(positions[child] for child in node.children))
                for node in ordered)
        values = [None] * len(self._evaluation_order)
        try:
            for index, (node, children) in enumerate(self._evaluation_order):
                if node.kind == 'num':
                    value = float(node.text)
                elif node.kind == 'name':
                    if node.text not in inputs:
                        raise ValueError(
                            f'Unresolved motion input {node.text[:80]!r}')
                    value = float(inputs[node.text])
                elif node.kind == 'binop':
                    if len(children) == 2:
                        value = operators[node.op](values[children[0]],
                                                   values[children[1]])
                    else:
                        # Retain Python's original arity error for malformed
                        # graphs; supported binary nodes need no temporary
                        # list.
                        args = [values[child] for child in children]
                        value = operators[node.op](*args)
                elif node.kind == 'unary':
                    args = [values[child] for child in children]
                    value = -args[0] if node.op == '-' else +args[0]
                elif (node.kind == 'call'
                      and node.op in degree_math.SYMBOLIC_BUILTINS):
                    args = [values[child] for child in children]
                    # Every child is numeric. These are precisely the
                    # built-ins used by the numeric faces of
                    # degree_math.min/max.
                    if node.op == 'min':
                        value = (min(*args) if len(args) == 2
                                 else degree_math.min(*args))
                    elif node.op == 'max':
                        value = (max(*args) if len(args) == 2
                                 else degree_math.max(*args))
                    else:
                        value = getattr(degree_math, node.op)(*args)
                elif node.kind == 'when':
                    value = (values[children[1]] if values[children[0]] != 0
                             else values[children[2]])
                else:
                    raise ValueError(f'Cannot numerically resolve {node!r}')
                values[index] = value
        except _HELD_FAILURES:
            # A graph with no conditional raises where it always has. One
            # holding a conditional is evaluated again holding failures,
            # so a side not chosen counts for nothing.
            if not any(node.kind == 'when'
                       for node, _children in self._evaluation_order):
                raise
            return self._evaluated_holding(inputs, operators, degree_math)
        return values[-1]

    def _evaluated_holding(self, inputs, operators, degree_math):
        """Every node in postorder, a failure held rather than raised: a
        conditional takes its chosen side's value or failure, any other
        node consuming a failure holds the earliest it consumes, and the
        root raises the one it holds -- the first in postorder among those
        its value depends on, as the evaluation above raises."""
        values = [None] * len(self._evaluation_order)
        for index, (node, children) in enumerate(self._evaluation_order):
            if node.kind == 'when':
                condition = values[children[0]]
                if type(condition) is _Held:
                    value = condition
                else:
                    value = values[children[1] if condition != 0
                                   else children[2]]
            else:
                args = [values[child] for child in children]
                value = _earliest(args)
                if value is None:
                    try:
                        value = _node_value(node, args, inputs, operators,
                                            degree_math)
                    except _HELD_FAILURES as failure:
                        value = _Held(failure, index)
            values[index] = value
        if type(values[-1]) is _Held:
            raise values[-1].failure
        return values[-1]

    # Each operator builds its node directly: one call per operation.
    def __add__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '+', (self._expression_node, as_node(other))))

    def __sub__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '-', (self._expression_node, as_node(other))))

    def __mul__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '*', (self._expression_node, as_node(other))))

    def __truediv__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '/', (self._expression_node, as_node(other))))

    def __mod__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '%', (self._expression_node, as_node(other))))

    def __pow__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '^', (self._expression_node, as_node(other))))

    def __radd__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '+', (as_node(other), self._expression_node)))

    def __rsub__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '-', (as_node(other), self._expression_node)))

    def __rmul__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '*', (as_node(other), self._expression_node)))

    def __rtruediv__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '/', (as_node(other), self._expression_node)))

    def __rmod__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '%', (as_node(other), self._expression_node)))

    def __rpow__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '^', (as_node(other), self._expression_node)))

    def __lt__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '<', (self._expression_node, as_node(other))))

    def __le__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '<=', (self._expression_node, as_node(other))))

    def __gt__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '>', (self._expression_node, as_node(other))))

    def __ge__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '>=', (self._expression_node, as_node(other))))

    def __eq__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '==', (self._expression_node, as_node(other))))

    def __ne__(self, other):
        return GraphValue(ExpressionNode(
            'binop', '!=', (self._expression_node, as_node(other))))

    def __neg__(self):
        return GraphValue(ExpressionNode('unary', '-', (self._expression_node,)))

    def __abs__(self):
        return call('abs', self)


def _node_value(node, args, inputs, operators, degree_math):
    """One node's value from its operands' values: the dispatch of
    `GraphValue.evaluate`, node kind for node kind, for the evaluation
    that holds failures. The conditional is that evaluation's own."""
    if node.kind == 'num':
        return float(node.text)
    if node.kind == 'name':
        if node.text not in inputs:
            raise ValueError(f'Unresolved motion input {node.text[:80]!r}')
        return float(inputs[node.text])
    if node.kind == 'binop':
        return operators[node.op](*args)
    if node.kind == 'unary':
        return -args[0] if node.op == '-' else +args[0]
    if node.kind == 'call' and node.op in degree_math.SYMBOLIC_BUILTINS:
        if node.op == 'min':
            return min(*args) if len(args) == 2 else degree_math.min(*args)
        if node.op == 'max':
            return max(*args) if len(args) == 2 else degree_math.max(*args)
        return getattr(degree_math, node.op)(*args)
    raise ValueError(f'Cannot numerically resolve {node!r}')


def call(name, *args):
    return GraphValue(ExpressionNode('call', name, tuple(as_node(x) for x in args)))


def symbol(name):
    return GraphValue(ExpressionNode('name', text=name))


def get_animation_time():
    return symbol('$t')


def depends_on_time(value):
    node = symbolic(value)
    if node is None:
        return False
    return any((item.kind == 'name' and item.text == '$t') or
               (item.kind == 'raw' and '$t' in item.text)
               for item in postorder([node]))


def scalar(value, graph=False):
    """A producer collects native roots; standalone callers get the closed
    text."""
    if graph:
        node = symbolic(value)
        if node is not None:
            return node
    return str(value)


def restore_scalar(value):
    if isinstance(value, str):
        from machinome.core.expressions import parse, ExpressionError
        try:
            node = parse(value)
        except ExpressionError:
            return GraphValue(ExpressionNode('raw', text=value))
        if node.kind == 'num':
            return value
        return GraphValue(node)
    return value
