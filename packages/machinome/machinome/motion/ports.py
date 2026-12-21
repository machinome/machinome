# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Values that flow between nodes.

A driver's state is a number in the driver's own native unit -- a
stepper counts microsteps, a leadscrew turns degrees -- while the
geometry consuming it works in design units. A port is where that
conversion is declared once, next to the mechanism that owns it,
instead of being open-coded into every render() that reads the driver.

Two things are deliberately separate here. The DECLARATION is a class
attribute: stateless metadata (domain, unit, direction, scale) shared
by every instance of the node class, and readable off the class itself
so later tooling can enumerate a mechanism's connection points without
constructing it. The bound VALUE lives in a per-instance slot the
descriptor materializes on first access, so two instances of one node
class never share a value. The spike (ADR-056, spike/FINDINGS.md seam
2) conflated the two for drivers and had to reset() its way out; ports
do not repeat that.

Ports are kinematic in this version: a port carries an effort-like
value only. The bond-graph flow variable (torque, force) ADR-056
sketches is deliberately absent rather than half-present -- adding it
is a future spec change, and code written against a port that has no
flow slot cannot quietly come to depend on a wrong one.

`Time` lives here too, as the refusal of a declared time base: a
model declares no time and reads none. Every machine has one clock, in
elapsed seconds, banked by its simulation as `time`.
"""

from contextlib import contextmanager

from machinome.node.phase import (current, current_enumeration, note_bound,
                                   note_read, note_unbound_read)
from machinome.units.label import _declared

#: The bank id of every machine's clock, and the free name a document
#: publishes it under: one string for the producer and the engine.
CLOCK_NAME = 'time'


class BoundPort:
    """The per-instance value slot of one declared port.

    Holds no history: every simulate() rebinds it absolutely, exactly as
    an assembly's re-simulation expresses absolute kinematics. `value`
    is None until something binds it -- an unbound port is a wiring
    mistake to be seen, not a zero to be silently assumed. A read is
    reported to the lifecycle phase, so a render() that reads a port is
    known for the legacy render it is.
    """

    # The wiring that owns this slot, as (declaring class, child
    # attribute, keyword), or None. A wired coordinate has exactly one
    # binder: the wiring rebinds it at the end of every simulate() of
    # the parent that declared it, so a hand binding of the same slot
    # would be silently overwritten and is refused instead.
    wired_from = None

    # The mate whose wiring this is, when the wired coordinate is the
    # joint a mate installed on its moving child (OpenSpec change
    # ``place-parts-by-mate``): a hand binding is then refused naming the
    # mate's own coordinate as the one to bind.
    mated_by = None

    # What bound the value this slot holds, for the current enumeration
    # of the tree: None for the author's own code, and otherwise
    # whatever the framework was binding as -- a wiring, a relation, a
    # derived coordinate. A coordinate has exactly one binder per
    # enumeration, and this is what a double binding is refused by.
    binder = None

    # The enumeration (machinome.node.phase.Enumeration) whose bind
    # this value and binder belong to, or None before anything ever
    # bound this slot. See `clear_solved`.
    _enum_marker = None

    # The assembly whose OWN simulate phase most recently bound this
    # slot -- not necessarily the node the slot belongs to, which may be
    # a descendant several levels below whoever actually solved it -- or
    # None before anything bound it inside a phase. Set by
    # `phase.note_bound`; read by `couplings.ResolvedEnd.bound` to tell
    # a value still WAITING for that assembly's next attempt (this
    # enumeration) apart from one nothing due to run in this pass will
    # ever touch again.
    _bound_by = None

    def __init__(self, declaration, node):
        self.declaration = declaration
        self.node = node
        self._value = None

    @property
    def value(self):
        note_read('read port', self.declaration.name)
        if self._value is None:
            note_unbound_read(self)
        return self._value

    @value.setter
    def value(self, value):
        self._value = value

    @property
    def name(self):
        return self.declaration.name

    @property
    def domain(self):
        return self.declaration.domain

    @property
    def unit(self):
        return self.declaration.unit

    @property
    def out(self):
        return self.declaration.out

    @property
    def scale(self):
        return self.declaration.scale

    def __repr__(self):
        return (f'<{self.domain} port {self.name} of '
                f'{getattr(self.node, "name", self.node)}: {self.value!r}>')


class Coordinate:
    """What a port and a joint share as an END of a relation.

    `drives` is framework vocabulary and needs no import, so it lives on
    the declaration itself; the arithmetic is what builds a derived
    coordinate, `wrist + 2 * tool`. Both delegate to
    `machinome.motion.couplings` through a local import: couplings
    imports THIS module (a relation relates two ports), so the edge only
    goes one way at module scope.
    """

    def drives(self, other, ratio=None, offset=None, law=None):
        from machinome.motion.couplings import relate

        return relate(self, other, ratio, offset, law)

    def __and__(self, other):
        from machinome.motion.couplings import group_with

        return group_with(self, other)

    def __rand__(self, other):
        from machinome.motion.couplings import refuse_left_operand

        return refuse_left_operand(self, other)

    def _ref(self):
        from machinome.motion.couplings import coordinate_ref

        return coordinate_ref(self)

    def __add__(self, other):
        return self._ref() + other

    def __radd__(self, other):
        return self._ref() + other

    def __sub__(self, other):
        return self._ref() - other

    def __rsub__(self, other):
        return (-self._ref()) + other

    def __neg__(self):
        return -self._ref()

    def __mul__(self, other):
        return self._ref() * other

    def __rmul__(self, other):
        return self._ref() * other

    def __truediv__(self, other):
        return self._ref() / other

    def __float__(self):
        return float(self._ref())


class Port(Coordinate):
    """A port declaration, made as a class attribute on a node.

    A descriptor rather than an attribute created in __init__: the
    declaration must be readable off the CLASS (see declared_ports),
    and a node builds its children before calling super().__init__(),
    so there is no single point where instance ports could be created
    reliably. __get__ materializes the instance's slot lazily instead.

    `unit` is a label, `units.label.Label('mm')`: text printed beside the
    port's value and published with it, never used in a calculation, so
    nothing is converted because of it -- `scale` is what converts. Left
    out, the port shows no unit; a string is the deprecated spelling of
    the same label and warns (`machinome.units.label`).
    """

    # Set by each subclass: what kind of quantity this port carries.
    domain = None

    # The class the declaration was made on, set by __set_name__. A
    # wiring error has to be able to say which class a coordinate
    # belongs to when it is not the one wiring it.
    owner = None

    def __init__(self, unit=None, out=False, scale=None):
        # `scale` is design units per native unit of whatever drives
        # this port -- millimetres per microstep, say. It belongs to
        # the SINK because the sink is what knows its own design units;
        # a source has no idea what it will be wired to. `unit` is a
        # label (`machinome.units.label`), kept exactly as written.
        _declared(self, 'unit', unit)
        self.unit = unit
        self.out = out
        self.scale = scale
        self.name = None

    def __set_name__(self, owner, name):
        self.name = name
        self.owner = owner

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        # Kept under one private key rather than as a public attribute:
        # _attr_name_for scans a node's __dict__ to derive child names
        # from the attributes holding them, and skips private keys.
        slots = instance.__dict__.setdefault('_port_values', {})
        slot = slots.get(self.name)
        if slot is None:
            slot = slots[self.name] = BoundPort(self, instance)
        return slot

    def __set__(self, instance, value):
        # Assignment binds, exactly as connect() does, scale applied:
        # `unit.crank = angle + phase` in a render() is the natural verb
        # for feeding a declared port. Defining __set__ also makes this a
        # DATA descriptor, so an assignment can never quietly replace the
        # declaration with a raw number that a later read trips over.
        bind(self.__get__(instance), value)

    def __repr__(self):
        return f'<{self.domain} port declaration {self.name}>'


_wiring_depth = 0

# What the framework is currently binding AS, or None when the binding
# is the author's own. Module state of exactly the same shape as
# `_wiring_depth` above, and for the same reason: `bind` is the one
# binding path, and what reaches it has to be able to say who it is
# without every caller threading an argument through.
_binder = None


def held(slot):
    """Whether `slot` is a coordinate the simulation holds itself,
    outside every enumeration: it holds a value, and what bound it says
    it HOLDS (`holds`) -- a play's follower, posed by the engine from
    the memory it keeps. Read off the binder rather than its class, so
    this layer imports nothing of the simulation's."""
    return (getattr(slot, '_value', None) is not None
            and getattr(getattr(slot, 'binder', None), 'holds', False))


def _holding(binder):
    """Whether `binder` is one that holds the slots it binds."""
    return getattr(binder, 'holds', False)


#: The coordinates a CLOCKED simulation compiled a constraint for, as
#: `(id(node), joint name)` identities, held for the duration of ONE
#: request's pose and empty everywhere else.
#:
#: A MARK rather than a binder: a clocked simulation binds no joint
#: coordinate at all -- the relations bind them, and the double-binding
#: rule rests on that identity -- so taking the binder over would change
#: what the enumeration refuses. Empty by default, which is why the two
#: judgement sites take exactly the branch they take outside a run
#: (OpenSpec change ``a-bound-stops-the-request``, design section 10).
_clocked_marked = frozenset()


def clocked_owned(node, name):
    """Whether a CLOCKED simulation is, right now, the sole authority
    for the range of joint `name` on `node`."""
    if not _clocked_marked:
        return False
    return (id(node), name) in _clocked_marked


@contextmanager
def clocked_marking(marks):
    """Inside this, the clocked simulation judges the constraints it
    compiled and the enumeration does not."""
    global _clocked_marked
    previous = _clocked_marked
    _clocked_marked = frozenset(marks)
    try:
        yield
    finally:
        _clocked_marked = previous


@contextmanager
def binding_as(binder):
    """Inside this, every binding records `binder` as what bound it."""
    global _binder
    previous = _binder
    _binder = binder
    try:
        yield
    finally:
        _binder = previous


@contextmanager
def wiring_binding():
    """The wiring's own turn to bind: inside this, a wired coordinate
    accepts the binding it otherwise refuses.

    A wired coordinate has one binder, and it is the wiring. Everything
    else that reaches `bind` for such a slot -- an author's
    `self.wheel.turn = ...` in the parent that declared the wiring, a
    `connect()` into it -- is refused by name rather than silently
    overwritten at the end of the phase.
    """
    global _wiring_depth
    _wiring_depth += 1
    try:
        yield
    finally:
        _wiring_depth -= 1


def bind(sink, source):
    """Bind `sink`'s value from `source`, converting through the sink's
    declared scale. The one binding path: `connect()` and port
    assignment both come here.

    `source` is a bound port or a plain value; the value may be a
    symbolic animation expression, which flows through unresolved
    exactly as an operation value does. Binding belongs in simulate():
    done in render() it is reported to the phase like a read, because
    a once-only render() would bind once and never rebind.
    """
    note_read('bound port', sink.name)
    if held(sink) and not _holding(_binder):
        # A coordinate the simulation holds has exactly one binder, and
        # it is the simulation. Raised as the couplings capability's own
        # kind -- imported here rather than at module scope, because a
        # held binding exists only when couplings is already loaded, and
        # a module-scope import would close the cycle ADR-089 keeps open.
        from machinome.motion.couplings import DoublyBound, where

        phase = current()
        stated_by = (f'{type(phase.assembly).__name__}.simulate()'
                     if phase is not None
                     else f'{type(sink.node).__name__}')
        raise DoublyBound(
            f'{where(sink.node)}.{sink.name} is held by '
            f'{sink.binder.described()}, and {stated_by} would bind it '
            f'too. A coordinate has exactly one binder, and here the '
            f'simulation is it. Bind the coordinate only under a guard '
            f'that finds it unbound.')
    if (sink.wired_from is not None and not _wiring_depth
            and not _holding(_binder)):
        if sink.mated_by is not None:
            from machinome.motion.mates import refused_binding

            raise refused_binding(sink)
        parent, attribute, keyword = sink.wired_from
        raise ValueError(
            f"cannot bind '{keyword}' of {attribute}: {parent} declares "
            f"{attribute} = ...({keyword}=...), and that wiring binds it "
            f"at the end of every simulate() of {parent}. A wired "
            f"coordinate has one binder, so a binding here would be "
            f"overwritten; bind {parent}'s own coordinate instead, or "
            f"drop the wiring.")
    if isinstance(source, BoundPort):
        if source.value is None:
            # An unbound source is a wiring order mistake -- the
            # emitting node has not run yet -- and silently propagating
            # None would surface it much later, as a broken operation
            # value.
            raise ValueError(
                f'cannot connect {source.name} of '
                f'{getattr(source.node, "name", source.node)}: it has '
                'no value bound yet')
        value = source.value
    else:
        value = source
    if sink.scale is not None:
        value = value * sink.scale
    sink.value = value
    sink.binder = _binder
    # Which enumeration bound it, so a LATER assembly's `clear_solved`
    # -- reading its OWN stale record of having bound this same slot on
    # a PREVIOUS enumeration -- can tell that record apart from a FRESH
    # claim another assembly already made earlier in THIS one, and
    # leave that alone: two assemblies that alternate binding one
    # coordinate across runs (an ancestor's relation this run, this
    # node's own rest-default guard last run) must never have the
    # later one's belated clear erase the earlier one's fresh value.
    sink._enum_marker = current_enumeration()
    note_bound(sink)
    return sink


class RotationalPort(Port):
    """A port carrying an angle: a shaft, a crank, a stepper's count of
    microsteps around its own axis."""

    domain = 'rotational'


class TranslationalPort(Port):
    """A port carrying a position along an axis: a carriage, a piston,
    a lift."""

    domain = 'translational'


class SignalPort(Port):
    """A port carrying a dimensionless command value: an enable, a duty
    cycle, a setpoint -- something with no mechanical domain."""

    domain = 'signal'


def declared_ports(node_class):
    """Every port declared on `node_class`, by name.

    Reads the class dictionaries directly, so nothing is instantiated
    and no __get__ runs: a consumer can enumerate a mechanism's
    connection points from the class alone. Walked base-first so a
    subclass redeclaring an inherited port wins.

    A JOINT's coordinate is reported here too, under the joint's name,
    so every consumer of a node's connection points sees it without
    knowing what a joint is. The seam is the duck-typed `coordinate`
    attribute rather than an `isinstance` check on `Joint`, because
    `machinome.motion.joints` imports THIS module -- a joint owns a
    port -- and importing it back would close the cycle. A registry
    would be state where none is needed; one attribute is the whole
    contract, and a project adding a joint kind of its own inherits it.
    A DERIVED COORDINATE -- a linear formula over other coordinates,
    declared in a class body -- is reported here for the same reason and
    through the same seam: it owns a port carrying the domain and unit
    its terms share.

    A joint owning SEVERAL coordinates -- a `Free` -- offers them as a
    `coordinates` mapping whose keys are the names they already carry,
    `<joint name>.<coordinate name>`, and every one of them is reported
    under that name. So an enumerated port name is NOT guaranteed to be
    a Python identifier: a consumer reaches a coordinate by the name
    reported here, never by `getattr` on the node.
    """
    # The declaration belongs to the completed CLASS, including a generated
    # site-joint specialization. Keep the snapshot there rather than in a
    # process-global cache: a site's otherwise unreachable class must still
    # be collectable (its ports can refer back to their owner). Read only the
    # exact class's dictionary so a subclass never inherits a base map.
    # A Bound can enumerate ports inside a Joint's __set_name__, while its
    # coordinate still has a temporary None name. Cache only after NodeMeta
    # finishes all descriptor naming and declaration validation.
    complete = vars(node_class).get('_machinome_declarations_complete', False)
    cached = (vars(node_class).get('_machinome_declared_ports')
              if complete else None)
    if cached is not None:
        return dict(cached)

    ports = {}
    for klass in reversed(node_class.__mro__):
        for name, value in vars(klass).items():
            if isinstance(value, Port):
                ports[name] = value
                continue
            owned = getattr(value, 'coordinates', None)
            if (isinstance(owned, dict) and owned
                    and all(isinstance(port, Port)
                            for port in owned.values())):
                # A joint of any arity: the keys are already the full
                # names, so a joint owning one reports it under its own
                # name exactly as it always did.
                ports.update(owned)
            elif isinstance(getattr(value, 'coordinate', None), Port):
                ports[name] = value.coordinate
    # A caller has always owned its returned mapping. Cache immutable pairs
    # and return another mapping even for the first caller. Only publish the
    # cache after every duck-typed declaration probe has succeeded.
    if complete:
        setattr(node_class, '_machinome_declared_ports', tuple(ports.items()))
    return dict(ports)


def set_coordinate(node, name, value):
    """Bind the coordinate `name` of `node`, whatever kind of name it
    is: the one binding path a relation and a wiring take, and the one
    an author's own assignment takes.

    A name of one segment is an attribute of the node, and this is
    `setattr`. A name of several -- a coordinate of a joint owning
    several, `pose.roll` -- is NOT an attribute of the node, and
    `setattr(node, 'pose.roll', value)` would silently create an
    instance attribute and bind nothing; the head is read and the tail
    assigned on what it yields, so the joint's own view binds it and
    re-places the body.
    """
    head, _dot, tail = name.rpartition('.')
    setattr(getattr(node, head) if head else node, tail, value)


def get_coordinate(node, name):
    """The bound slot of the coordinate `name` of `node`, whatever kind
    of name it is: the reader that matches `set_coordinate`, and the
    pair that makes a name `declared_ports` reports a name the
    framework can read back as well as write.

    Mirrors `set_coordinate` segment for segment: a name of one part is
    an attribute of the node, and a name of several -- `pose.roll` -- is
    the head read and the tail taken off what it yields. What is
    returned is the SLOT -- the same `BoundPort` `node.pose.roll` itself
    yields, carrying the coordinate's domain, unit and scale -- not its
    value, so a slot nothing has bound reads back with `value is None`
    rather than being confused with a name that names no coordinate at
    all.

    A name the enumerator does not report is refused by name, naming
    the node, the name asked for and the names it does report, rather
    than answered with `None`: the membership test is against
    `declared_ports`, not against `getattr`, so a declared PARAMETER
    whose name resembles a coordinate's cannot answer for one.
    """
    reported = declared_ports(type(node))
    if name not in reported:
        names = ', '.join(sorted(reported)) or 'none'
        raise AttributeError(
            f"{type(node).__name__} has no coordinate '{name}'; "
            f"declared_ports reports: {names}.")
    head, _dot, tail = name.rpartition('.')
    return getattr(getattr(node, head) if head else node, tail)


class Time:
    """Refused: a model declares no time base and reads no time.

    Every machine has one clock, in elapsed seconds from rest, which a
    test reads as `sim.time` and nothing in a model reads. A part that
    moved with time is a motor, `on = Driver(default=1)` and
    `on.drives(part, rate=...)`; what repeats is a law of the part the
    motor turns; what the machine remembers is a `State` with `commits`;
    a sequence with an end is an `Instruction`. Each spelling of the
    declaration raises `TypeError` where it is written, saying so.
    """

    def __init__(self, loop=None, **words):
        stated = ', '.join(([f'loop={loop!r}'] if loop is not None else [])
                           + [f'{word}={value!r}'
                              for word, value in words.items()])
        raise TypeError(
            f'time = Time({stated}) is not a word of machinome: a machine '
            f'does not loop, and a model reads no time. A part that moved '
            f'with time is a motor, on = Driver(default=1) and '
            f'on.drives(<part>, rate=...); what repeats is a law of the '
            f'part the motor turns; a sequence with an end is an '
            f'Instruction.')

    @classmethod
    def running(cls):
        raise TypeError(
            'time = Time.running() is not a word of machinome: delete it. '
            'Every machine is simulated the same way: a part that goes at a '
            'rate is a motor, on.drives(<part>, rate=...), and a law that '
            'remembers is a State written by commits.')

    @classmethod
    def elapsed(cls):
        raise TypeError(
            'time = Time.elapsed() is not a word of machinome: delete it. '
            'Every machine has the clock, and a model reads no time: a part '
            'that moves with time is moved by a signal and a rate=, '
            'on = Driver(default=1) and on.drives(<part>, rate=...).')

