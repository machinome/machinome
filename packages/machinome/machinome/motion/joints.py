# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A pair that places a body.

A revolute joint exists in every project in the catalogue and, until
this module, in no line of the framework: it was an emergent property of
the author having written `self.rotate(self.angle, [0, 0, 1])` and, when
the axis does not run through the moving part's own origin, of the frame
arithmetic that carries a pivot into that part's coordinates as well.
`Revolute` and `Prismatic` are the two one-coordinate lower pairs
stated once, next to the body they move.

`Orbit` is the third, and it is not a lower pair at all: a body whose
ATTITUDE never changes while a point of it travels the circle that point
makes about a line -- a cycloidal disk on its eccentric, a connecting
rod's big end on the crank pin, the lower half of a parallelogram leg.
It owns one coordinate, an angle, and places ONE translation. Which
point of the body it carries is the joint's own argument, `carries`,
defaulting to the body's own placed origin; how far that point stands
from the line, and where on the circle it starts, are DERIVED from the
point and the line and are never typed, which is what lets a project
that may not write its bore centre as a literal write the joint at all.

A joint is declared as a class attribute of the node it moves and says
WHERE that node may move, in that node's OWN REST FRAME -- the frame its
own `render()` states its geometry in::

    class Forearm(AssemblyNode):
        elbow = Revolute(axis=(0, 1, 0), at=(0, 0, 81.5),
                         range=(-135, 135))

A joint is stated in the frame of whoever declares it, and there are
two declarers. A class body is the body's own statement about itself,
so `axis` and `at` are read in that body's own frame -- MuJoCo's rule,
where a `<joint pos>` is a point of the body frame and defaults to its
origin. `at` defaults to `(0, 0, 0)`, the body's own origin, so a joint
whose line runs through the body's origin -- a wheel on its own
bearing, a gear on its own axle -- is written with no anchor at all.
The framework transforms nothing for this half: a joint's operations
were always placed INNERMOST, before every rest operation, in the
body's own frame, so there is nothing to carry the declared numbers
through. A body its parent ROTATES carries its joint line WITH it,
which is what lets one class placed at several sites, or at different
attitudes, state one joint and get the right line everywhere.

A joint passed as a KEYWORD where a parent DECLARES a child is the
PARENT's statement about a child it is placing -- URDF's rule, where a
`<joint><origin>` is a point of the parent link's frame::

    class Rack(AssemblyNode):
        screw = ZScrew(turn=Revolute(axis=(0, 0, 1)))

`axis` and `at` are read in the DECLARING PARENT's own frame this time,
and `at` defaults to `(0, 0, 0)`, the PARENT's own origin -- the same
sentence, one level out. A child the parent TRANSLATES therefore SWINGS
about the parent's origin rather than spinning on its own centre unless
`at` names the child's own placement, which is the point of the
default rather than a hazard: it is what lets a joint be stated with no
anchor at all where the parent's own origin already is the line -- a
gear-lock screw riding the shaft its own motor turns on, a finger joint
riding the fork pivot it is not itself centred on. `Orbit`'s `carries`
keeps its own exception to this rule (see `Orbit`): defaulted, it is
always the CHILD's own origin, never the parent's. Unlike a class
joint, a site joint's operations DO have to be carried: they are stated
in a different frame from the one they are placed in, so `place` runs
them through the inverse of the child's own rest placement first (see
`Joint._carry`) -- the one place in this module actual arithmetic
happens, and the one place a symbolic rest placement can still refuse a
binding. The two forms are told apart by the VALUE at the keyword, not
by where the code appears: a coordinate the DECLARING class already
owns is a wiring, as always; a fresh `Joint(...)`, built right there in
the keyword list and belonging to no class yet, is a site declaration
(`machinome.node.declarative.ChildDeclaration`).

A body may declare more than one freedom, and the ORDER they are
declared in is the order they compose in: the first declared is applied
closest to the body, the last declared is outermost, whatever order
their coordinates are bound in -- by hand, by a wiring, by a relation,
or by several relations a solver reached in an order the class body does
not show. A class read from top to bottom therefore reads a machine from
the body outward::

    class Chassis(AssemblyNode):
        roll  = Revolute(axis=(1, 0, 0))   # innermost
        pitch = Revolute(axis=(0, 1, 0))
        yaw   = Revolute(axis=(0, 0, 1))
        lift  = Prismatic(axis=(0, 0, 1))  # outermost

`declared_joints` is that order, and the whole of it: base classes
before the subclass, written order within a class body, a redeclared
joint keeping the position its base gave it. Hand-written motion on the
same node composes OUTSIDE the whole joint block, in call order among
itself (ADR-093).

A joint OWNS one coordinate, and that coordinate is a port: read on an
instance a joint IS its bound port slot, and assigning to it binds
through the one binding path `connect()` uses. It is not a `Port`
subclass, though: a port carries a value between nodes, while a joint
additionally places a body and carries an axis, an anchor and a range,
and subclassing would put `axis` on every port and let a wire into a
joint be typed as an ordinary port-to-port connection. Composition
keeps the two questions apart; `declared_ports` reports the coordinate
under the joint's name so every consumer of a node's connection points
sees it without knowing what a joint is, and `declared_joints` here is
the sibling for the code that needs the axis and the anchor.

Module scope imports `machinome.motion.ports`, and the unit check of
`machinome.units.label`, which imports nothing of machinome, and nothing
else: a joint owns a port, so that cost is unavoidable, and everything
from the node package -- the operations, the placement seam, the tree -- is reached
inside the method that needs it, exactly as `Time` reaches
`AssemblyNode`. Importing this module pulls no CAD backend, no B-rep
stack and no `trimesh`; the `matrix()` calls that pull `trimesh` happen
at binding time, inside a live render where geometry is loaded anyway.
"""

import math

from machinome.motion.ports import (BoundPort, Coordinate, Port,
                                     RotationalPort, TranslationalPort,
                                     bind, clocked_owned, get_coordinate)
from machinome.units.label import _declared


__all__ = ['Bound', 'Free', 'Joint', 'JointRangeError', 'Orbit',
           'Prismatic', 'Revolute', 'coordinates_of', 'declared_joints',
           're_place_declared_joints']


# How close to an exact 0, 1 or -1 a normalized axis component has to be
# before it IS that value. Normalizing a declared axis leaves
# floating-point residue -- `(0, 0, 3)` comes back as `(0, 0,
# 0.9999999999999999)` -- and whatever comes back is what the published
# document carries, so the residue is snapped away before anything reads
# it. A direction snaps to `1` or `-1` only as a whole
# (`_snapped_direction`): an axis a few millionths off a principal one
# keeps its components, only those within `_SNAP` of `0` becoming `0`,
# so it stays unit. An anchor is never snapped: it is published exactly
# as the author wrote it.
_SNAP = 1e-9

_MISSING = object()


class _DefaultAnchor(tuple):
    """The anchor a `Revolute` or a `Prismatic` gets when `at` is not
    written: the body's own origin, `(0, 0, 0)`, in every respect a
    tuple -- and ONE object, so a mate's freedom can tell "left out" from
    an explicit `at=(0, 0, 0)` by identity. Left out, a mate's anchor is
    the moving frame's origin; written, even as `(0, 0, 0)`, it is the
    moving child's own origin (`machinome.motion.mates`). A literal the
    author writes can never be this object."""

    __slots__ = ()


_DEFAULT_ANCHOR = _DefaultAnchor((0, 0, 0))


class _OwnPlacedOrigin:
    """What an `Orbit` declared at a SITE carries when its `carries` is
    left unstated: the body's OWN PLACED ORIGIN, the point the parent's
    `render()` put the node's origin at.

    A sentinel rather than a number, because the point is not known when
    a site joint's arguments resolve -- against the DECLARING PARENT,
    before the child is placed -- and because in the node's own frame it
    is exactly `(0, 0, 0)`, by definition and with no arithmetic, so
    carrying it through the inverted rest placement would only put
    floating-point residue in the commonest case.

    Cycle 2 deleted this sentinel as redundant: in a class-body joint's
    own frame a defaulted `carries` already IS `(0, 0, 0)`, with no
    carry to distinguish it from. At a declaration site the two
    defaults -- `at` to the parent's origin, `carries` to this -- no
    longer collapse onto one point, which is exactly what lets
    OpenCycloid's four defaulted `Orbit`s bind again (evidence.md,
    task 2.1).
    """

    def __repr__(self):
        return "the body's own placed origin"


_OWN_PLACED_ORIGIN = _OwnPlacedOrigin()


class JointRangeError(ValueError):
    """A joint was bound to a number outside its declared range."""


class Bound:
    """One bound of a `range`, stated over the joint's OWN coordinate AND
    the coordinates it names.

    `expression` is applied to the joint's own coordinate FIRST and then
    to each read, in the order `reads` states them -- so a `Bound` with
    no reads means exactly what a one-argument callable bound means, and
    the two are told apart by nothing but what they carry.

    `reads` takes what a relation's end takes, through the same
    `coordinate_ref`: a joint or port the declaring body owns, a path
    through child declarations, or a driver of the declaring class. A
    moving mate names its generated child joint in this context. A mate
    freedom's Bound reads belong to the assembly declaring the mate;
    that scope does not change the joint's child-frame axis or anchor. A
    read IS a source, so each one's own `check('driver')` runs here, in
    the executing class body, where a declaration held in a list and a
    path through a repeat are refused by the very messages the same end
    of a relation gets. The two checks that need the DECLARING CLASS --
    that the read is declared on it, and that it does not name the
    bounded coordinate itself -- fire where a relation's do, once the
    class exists (`Joint.__set_name__`, and
    `ChildDeclaration.__set_name__` for a site joint, and after installation
    for a mate's generated joint). A Bound returned by a mate range factory
    is checked when the returned pair becomes available, without resolving
    the read values during child construction.

    NOT callable, deliberately: `Joint._span` tells a whole-range
    callable from a bound by POSITION, and its first test is
    `callable(declared)`.
    """

    __slots__ = ('expression', 'reads')

    def __init__(self, expression, reads=()):
        from machinome.motion import couplings

        if not callable(expression):
            raise TypeError(
                f'Bound({expression!r}) is not callable: a bound is an '
                f"expression over the joint's own coordinate and the "
                f'coordinates it reads, applied to one token for each.')
        if isinstance(reads, (str, bytes)) or not _sized_any(reads):
            reads = (reads,)
        self.expression = expression
        self.reads = tuple(couplings.coordinate_ref(value, role='read')
                           for value in reads)
        for ref in self.reads:
            ref.check('driver')

    def described(self):
        named = ', '.join(ref.described() for ref in self.reads)
        return f'a bound reading ({named})' if named else 'a bound'

    def arguments(self, own, values):
        """`expression` applied to the joint's own value first and then
        to each read, in declared order."""
        return self.expression(own, *values)

    def resolve(self, declarer):
        """One `ResolvedEnd` per read, against the joint's DECLARER."""
        from .mechanical import resolve_endpoint
        return tuple(resolve_endpoint(ref, declarer) for ref in self.reads)

    def __repr__(self):
        return f'<Bound {self.described()}>'


def _snapped(value):
    """`value`, or the exact 0, 1 or -1 it is within `_SNAP` of."""
    for exact in (0, 1, -1):
        if abs(value - exact) <= _SNAP:
            return exact
    return value


def _snapped_direction(components):
    """The normalized direction `components`, snapped only as a whole:
    exactly the principal axis it lies along, in the integers `0`, `1`
    and `-1`, when EVERY component is within `_SNAP` of one of them;
    otherwise each component within `_SNAP` of `0` is the integer `0`
    and every other component is kept as computed.

    Snapping one component to `-1` while another stays `6.33e-6` -- the
    direction a URDF's `rpy="1.57079 0 0"` states -- would leave the
    direction `1 + 2e-11` long; a direction snapped this way stays unit
    (snap-keeps-the-triad-unit). Used for a joint's axis and for a
    frame's `x`, `y` and `z` on its snapped path alike."""
    components = tuple(components)
    nearest = []
    for component in components:
        for exact in (0, 1, -1):
            if abs(component - exact) <= _SNAP:
                nearest.append(exact)
                break
        else:
            return tuple(0 if abs(component) <= _SNAP else component
                         for component in components)
    return tuple(nearest)


def _where(node):
    """How a node is named in a joint's error: its path under the root
    of the tree it hangs in, or its name and class when nothing has
    linked it yet.

    A node bound before any walker linked it has no path -- the names
    a path is made of are the ones a parent derives from the attribute
    holding the child -- and inventing one would name the wrong node.
    """
    from machinome.node.assembly import top_of
    from machinome.node.qualified import DriverIdError, instance_path

    root = top_of(node)
    if root is not node:
        try:
            path = instance_path(node, root)
        except DriverIdError:
            path = ()
        if path:
            return '.'.join(path)
    return f'{node.name} ({type(node).__name__})'


def _binding_site(node, joint):
    """Where `joint`'s coordinate on `node` is bound, for the head of a
    range refusal: `(site, named)`, the node to name with `_where` and
    the words naming the coordinate there.

    A joint a MATE installed from its freedom is bound only through the
    mate's coordinate on the assembly that states it, so the refusal
    names that assembly -- the node's linked parent -- and `mate
    '<name>'` (OpenSpec change ``name-what-is-refused``). Anything else,
    a joint of the node's own or given at a declaration site, is named
    as it always was: the node and `joint '<name>'`. So is a mate's
    joint whose child is not linked under that assembly yet, since there
    is no assembly in hand to name.
    """
    mate = getattr(joint, 'installed_by', None)
    parent = getattr(node, '_parent', None)
    if (mate is not None and parent is not None
            and isinstance(parent, mate.owner)):
        return parent, f"mate '{mate.name}'"
    return node, f"joint '{joint.name}'"


class Joint(Coordinate):
    """The shared base of the one-coordinate lower pairs.

    A data descriptor, so an assignment binds the coordinate instead of
    quietly replacing the declaration with a raw number. Stateless class
    metadata like a port declaration: the bound value lives in the
    instance's own port slot, and the resolved axis, anchor and range
    live in the instance's own `_joint_arguments`.

    `unit` is a label, `units.label.Label('deg')`: text printed beside
    the coordinate's value and published with it, never used in a
    calculation, so a `range` is in whatever the coordinate's numbers
    are and nothing is converted. Left out it is the subclass's
    `default_unit`, `'deg'` on a `Revolute` and an `Orbit` and `'mm'` on
    a `Prismatic`; a string is the deprecated spelling of the same label
    and warns (`machinome.units.label`).
    """

    # The port kind the subclass's coordinate is, and the unit it
    # carries when the declaration names none.
    coordinate_kind = None
    default_unit = None
    # Whether a MATE installed this joint from a freedom that states its
    # axis or range as a function of the ASSEMBLY
    # (`machinome.motion.mates._install`): such a joint is resolved by
    # `ChildDeclaration.realize`, with the assembly in hand, never in the
    # child's own constructor and never lazily against the child.
    _resolved_by_mate = False

    def __init__(self, axis, at=(0, 0, 0), range=None, unit=None):
        self.axis = axis
        self.at = at
        self.range = range
        # A label (`machinome.units.label`), checked as written, before the
        # default stands in for a unit left out, so the default is never
        # taken for an author's string.
        _declared(self, 'unit', unit, self.default_unit)
        self.unit = self.default_unit if unit is None else unit
        self.name = None
        self.owner = None
        # Whether a DECLARATION SITE gave this joint to a child, rather
        # than the child's own class body: set by
        # `machinome.node.declarative.ChildDeclaration.__init__` the
        # moment a fresh `Joint(...)` -- one whose `owner` is still
        # None -- is found among a declaration's keywords. A
        # class-declared joint never sees this flip: this instance IS
        # the class attribute, and `__set_name__` sets `owner` to the
        # class that declares it before anything reads this flag.
        self._declared_at_site = False
        # Whether a mate took this joint as its FREEDOM
        # (`machinome.motion.mates`): the one place a `Revolute` may be
        # written without an axis. Set by the mate statement the moment
        # it is claimed, so a freedom that was ALSO assigned in the body
        # is refused by the mate, by name, rather than here.
        self._mate_freedom = False
        # The one coordinate this joint owns. Created here rather than
        # per instance for the same reason a port declaration is class
        # metadata: it must be readable off the class, and the VALUE it
        # names lives in the instance's slot, not here.
        self.coordinate = self.coordinate_kind(unit=self.unit)
        # And the general form of the same fact: every coordinate this
        # joint owns, by the FULL name it answers to. A joint owning one
        # keeps `coordinate` as well and names it after the joint; a
        # joint owning several -- a `Free` -- has no `coordinate` at
        # all, which is what makes every "one coordinate" seam refuse it
        # rather than mis-handle it.
        self.coordinates = {self.name: self.coordinate}

    ##############################################
    # Declaration

    def _refuse_shadowing(self, owner, name):
        for klass in owner.__mro__[1:]:
            existing = vars(klass).get(name, _MISSING)
            if existing is _MISSING or isinstance(existing, Joint):
                # Absent, or an inherited joint this one redeclares --
                # base-first enumeration lets a subclass redeclare, and
                # that stays legal.
                continue
            raise TypeError(
                f"joint '{name}' on {owner.__name__} would shadow "
                f"{klass.__name__}.{name}, which a read of the joint would "
                f"then hide for good. A joint is read as an attribute of "
                f"its node, so its name has to be free on that node: "
                f"rename the joint.")

    def __set_name__(self, owner, name):
        if self.axis is None and not self._mate_freedom:
            mate = getattr(self, 'installed_by', None)
            # A joint a mate installed from its freedom is refused naming
            # the MATE on the assembly that states it: `owner` here is
            # the moving child's specialized class, which the author
            # never wrote this joint on.
            where = (f"{mate.owner.__name__}.{mate.name}: the mate's "
                     f"freedom" if mate is not None
                     else f"{owner.__name__}.{name}")
            raise TypeError(axisless_refusal(type(self), where))
        self._refuse_shadowing(owner, name)
        self.name = name
        self.owner = owner
        if not self._declared_at_site and getattr(self, 'installed_by', None) is None:
            # The two checks that need the DECLARING CLASS. A SITE
            # joint's own `__set_name__` cannot serve: `_specialize`
            # fires it against the specialized CHILD class, which is not
            # the declarer and holds neither the sibling children nor
            # the drivers a read may name. `ChildDeclaration.__set_name__`
            # runs them there instead, where `owner` IS the declarer.
            self.check_bound_reads(owner)
        # The coordinate answers to the joint's own name: it is what
        # `declared_ports` reports, and what an error about the binding
        # has to be able to say.
        self.coordinate.name = name
        self.coordinate.owner = owner
        self.coordinates = {name: self.coordinate}

    def declared_bounds(self):
        """Every `Bound` in this joint's declared range, by side.

        Read off the DECLARATION rather than off a resolved span: the
        class-definition checks run before any instance exists.
        """
        declared = self.range
        if declared is None or callable(declared):
            return ()
        if isinstance(declared, (str, bytes)) or not _sized(declared, 2):
            # Not a pair: refused at realization, by `_span`, where the
            # message names the class and the argument.
            return ()
        return tuple((side, bound) for side, bound
                     in zip(('lower', 'upper'), declared)
                     if isinstance(bound, Bound))

    def check_bound_reads(self, owner, span=None):
        """The class-definition checks a `Bound`'s reads need the
        DECLARING CLASS for: that the read is declared on it, and that it
        does not name the coordinate being bounded."""
        bounds = (self.declared_bounds() if span is None else
                  tuple((side, bound) for side, bound in zip(('lower', 'upper'), span)
                        if isinstance(bound, Bound)))
        if not bounds:
            return
        from .mechanical import check_reads, endpoint_key
        from .couplings import OwnRef, PathRef
        from machinome.node.declarative import ChildDeclaration, declared_children

        mate = getattr(self, 'installed_by', None)
        target = OwnRef(mate if mate is not None else self)
        if self._declared_at_site:
            for child in declared_children(owner).values():
                if (isinstance(child, ChildDeclaration)
                        and declared_joints(child.node_class).get(self.name) is self):
                    target = PathRef(child, (self.name,), self)
                    break
        target_key = endpoint_key(target, owner)
        for side, bound in bounds:
            for ref in bound.reads:
                self._refuse_self_read(owner, ref, side)
            check_reads(bound, owner, target_key)

    def _refuse_self_read(self, owner, ref, side):
        from machinome.motion.couplings import OwnRef

        # Only a reference to a coordinate the DECLARING body owns can
        # be this joint's own: a path always steps through a child, and
        # a driver is never a joint's coordinate.
        if not isinstance(ref, OwnRef):
            return
        if ref.declared is not self and ref.declared is not self.coordinate:
            return
        raise TypeError(
            f"{owner.__name__}: the {side} bound of joint "
            f"'{self.name}' reads '{ref.described()}', which is the "
            f"joint's OWN coordinate. A bound is applied to that "
            f"coordinate first, before every read, so naming it again "
            f"would give one value two positions: drop it from reads=.")

    def declarer_of(self, node):
        """The instance a `Bound`'s reads resolve against: the node
        itself for a class-declared joint, the realized declaring parent
        for a site-declared or mate-generated one. A mate's geometric
        arguments remain in the moving child's own rest frame."""
        if not self._declared_at_site and getattr(self, 'installed_by', None) is None:
            return node
        parent = getattr(node, '_parent', None)
        if parent is None:
            mate = getattr(self, 'installed_by', None)
            if mate is not None:
                raise JointRangeError(
                    f"{_where(node)}: joint '{self.name}' is generated by "
                    f"mate '{mate.name}', so its Bound reads resolve against "
                    f"the declaring assembly {mate.owner.__name__}; this "
                    "child is not linked under that assembly yet.")
            raise JointRangeError(
                f"{_where(node)}: joint '{self.name}' is declared at the "
                f"site that holds this node, so the coordinates its bound "
                f"reads are resolved against the DECLARING PARENT -- and "
                f"this node is not linked under one yet.")
        return parent

    def bound_reads(self, node, side):
        """The resolved reads of this joint's `side` bound, against the
        declarer, cached per node and per joint name in a cache OF ITS
        OWN -- never in `_joint_arguments`, whose index 3 an `Orbit`'s
        carried point already occupies."""
        cache = node.__dict__.setdefault('_joint_bound_reads', {})
        key = (self.name, side)
        found = cache.get(key)
        if found is None:
            bound = self.arguments(node)[2][0 if side == 'lower' else 1]
            declarer = self.declarer_of(node)
            self.check_bound_reads(type(declarer), self.arguments(node)[2])
            found = cache[key] = bound.resolve(declarer)
        return found

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return self.coordinate.__get__(instance)

    def __set__(self, instance, value):
        slot = self.coordinate.__get__(instance)
        self._refuse_out_of_range(instance, value)
        bind(slot, value)
        self.place(instance, slot.value)

    def __repr__(self):
        return (f'<{type(self).__name__} {self.name} '
                f'axis={self.axis!r} at={self.at!r}>')

    ##############################################
    # Arguments

    def resolve(self, node, values):
        """This instance's `(axis, at, range)`: every component a plain
        number, the axis normalized and snapped as a whole by
        `_snapped_direction` -- exactly the principal axis it is within
        `1e-9` of in every component, else only its components within
        `1e-9` of `0` made `0`, so it stays unit --, or `ParameterError`
        naming the class, the joint and the argument at fault. The anchor is NOT snapped:
        it is published exactly as the author wrote it.

        A subclass that declares a further argument -- an `Orbit`'s
        `carries` -- appends it here, through the same `_vector` path,
        so its refusals read like `at`'s by construction. `place`
        unpacks the first three and `_refuse_out_of_range` still reads
        index 2, so the range never moves.
        """
        axis = self._vector(node, values, self.axis, 'axis')
        anchor = self._vector(node, values, self.at, 'at')
        span = self._span(node, values)
        length = math.sqrt(sum(component ** 2 for component in axis))
        if length < _SNAP:
            raise self._refusal(
                node, 'axis',
                f'{self.axis!r} has no direction: an axis of zero length '
                f'states no line to move about')
        normalized = _snapped_direction(component / length
                                        for component in axis)
        return normalized, anchor, span

    def _refusal(self, node, argument, detail):
        from machinome.parameters import ParameterError

        return ParameterError(
            f"{type(node).__name__}.{self.name}: {argument} -- {detail}")

    def _resolved(self, node, operand, argument):
        return resolved_operand(
            node, operand, argument,
            lambda argument, detail: self._refusal(node, argument, detail))

    def _vector(self, node, values, declared, argument):
        """`declared` as three plain numbers, by `resolved_vector`'s
        rule, refused naming this joint."""
        return resolved_vector(
            node, declared, argument,
            lambda argument, detail: self._refusal(node, argument, detail))

    def _span(self, node, values):
        declared = self.range
        if declared is None:
            return None
        if callable(declared):
            try:
                declared = declared(node)
            except Exception as failure:
                raise self._refusal(
                    node, 'range',
                    f'the callable raised {type(failure).__name__}: '
                    f'{failure}') from None
        if isinstance(declared, (str, bytes)) or not _sized(declared, 2):
            raise self._refusal(
                node, 'range', f'{declared!r} is not a (lo, hi) pair')
        bounds = []
        for bound in declared:
            if bound is None or callable(bound) or isinstance(bound, Bound):
                # `None` is unbounded on that side, and a CALLABLE states
                # the bound as an expression over the joint's OWN
                # coordinate: neither is a number now, and neither is
                # resolved here. Both are applied where the bound is
                # USED -- at the value being bound, and once per tick
                # from the committed bank under a running root. A
                # `Bound` that READS other coordinates is carried
                # through the same way and evaluated later still: at the
                # close of the enumeration that bound the coordinate, or
                # along the tick's path under a running root.
                bounds.append(bound)
                continue
            value = self._resolved(node, bound, 'range')
            if not _is_number(value):
                raise self._refusal(
                    node, 'range', f'bound {value!r} is not a number')
            bounds.append(value)
        low, high = bounds
        if _is_number(low) and _is_number(high) and low > high:
            # The ordering is required where both bounds resolve to
            # numbers at realization, and checked where each is evaluated
            # otherwise.
            raise self._refusal(
                node, 'range',
                f'({low!r}, {high!r}) is reversed: a range is (lo, hi)')
        return (low, high)

    def arguments(self, node):
        """The resolved `(axis, at, range)` for `node` -- and whatever
        further argument the subclass declares after them -- resolving
        them now for a node the realization path never reached.

        A joint a mate installed from a function of its assembly is the
        exception: only the assembly can resolve it, so a node the
        realization path never reached is refused, naming the mate and
        its assembly, and the function is never called with the node."""
        resolved = node.__dict__.setdefault('_joint_arguments', {})
        found = resolved.get(self.name)
        if found is None:
            if self._resolved_by_mate:
                raise self._unreached_by_mate(node)
            found = resolved[self.name] = self.resolve(
                node, node.__dict__.get('_parameters', {}))
        return found

    def _unreached_by_mate(self, node):
        from machinome.parameters import ParameterError

        mate = self.installed_by
        owner = mate.owner.__name__
        child = mate.moving.root._name
        return ParameterError(
            f"{type(node).__name__}.{self.name}: this is the joint the mate "
            f"{owner}.{mate.name} gives '{child}', and its freedom states a "
            f"function of {owner}, called with the realized {owner} as it "
            f"builds '{child}'. This {type(node).__name__} was built "
            f"outside {owner}, so there is no {owner} to call it with; the "
            f"function is never called with the moving part itself. Build "
            f"it as the child '{child}' of a {owner}.")

    ##############################################
    # Binding

    def _refuse_out_of_range(self, node, source):
        span = self.arguments(node)[2]
        if span is None:
            return
        value = source.value if isinstance(source, BoundPort) else source
        if not _is_number(value):
            # A symbolic binding -- an expression in the animation time,
            # a driver token -- has no value here to judge, and an
            # unbound source is bind()'s refusal to make, not this one's.
            return
        if isinstance(span[0], Bound) or isinstance(span[1], Bound):
            # Judged when the enumeration that bound it CLOSES, over the
            # values the reads then hold.
            from machinome.node import phase

            phase.note_bound_binding(node, self, value)
        if clocked_owned(node, self.name):
            # A CLOCKED simulation compiled a constraint for this
            # coordinate and is, for the duration of this request's
            # pose, its SOLE AUTHORITY: it located the stop, clipped the
            # request to it and judged the final bank through the same
            # chain, so re-judging here in a DIFFERENT evaluation order
            # of the same arithmetic could refuse a legitimate stop by an
            # ulp. One authority judges one binding -- ADR-113's own rule
            # for the run, taken for the clocked request (OpenSpec change
            # ``a-bound-stops-the-request``, design section 10). The
            # binding is still RECORDED above, so the close of the
            # enumeration consults the same mark rather than never
            # hearing of it.
            return
        low = self._bound_at(node, span[0], value, 'lower')
        high = self._bound_at(node, span[1], value, 'upper')
        if low is not None and high is not None and low > high:
            site, named = _binding_site(node, self)
            raise JointRangeError(
                f"{_where(site)}: {named} declares a range "
                f"whose bounds evaluate at {value!r} to ({low}, {high}), "
                f"which is reversed: a range is (lo, hi). A bound stated "
                f"as an expression is evaluated at the value being bound, "
                f"and it has to order with the other one there.")
        if (low is None or low <= value) and (high is None or value <= high):
            return
        site, named = _binding_site(node, self)
        side = 'below its low' if low is not None and value < low \
            else 'above its high'
        raise JointRangeError(
            f"{_where(site)}: {named} declares the range "
            f"{'unbounded' if low is None else low} to "
            f"{'unbounded' if high is None else high} "
            f"{self.unit or 'units'}, and {value!r} is "
            f"outside it, {side} bound. A range refuses the binding "
            f"rather than clamping it, because a pose outside the joint's "
            f"travel is a mistake in what drives it.")

    def _bound_at(self, node, bound, value, side):
        """One bound as a number AT the value being bound: `None` for
        unbounded, and a CALLABLE applied to that value.

        A bound that is not satisfied at its own argument forbids every
        value, and this is where it says so by name -- there is nowhere
        earlier, because the bound is a function of what is being bound.

        A `Bound` that READS other coordinates is `None` here -- the
        DEFERRAL: the coordinates it reads are bound by the solver in an
        order the author does not state, so judging it at the moment of
        binding would pass or fail by solver order. The binding is
        recorded on the open enumeration instead and judged when that
        enumeration closes (`couplings.refuse_bounds`), and the other
        side is judged here alone.
        """
        if isinstance(bound, Bound):
            return None
        if bound is None or not callable(bound):
            return bound
        try:
            evaluated = bound(value)
        except Exception as failure:
            site, named = _binding_site(node, self)
            raise JointRangeError(
                f"{_where(site)}: {named} states its {side} "
                f'bound as an expression over its own coordinate, and '
                f'evaluating it at {value!r} raised '
                f'{type(failure).__name__}: {failure}. A bound is applied '
                f'to the value being bound, so it has to be a function of '
                f'it alone.') from None
        if not _is_number(evaluated):
            site, named = _binding_site(node, self)
            raise JointRangeError(
                f"{_where(site)}: {named} states its {side} "
                f'bound as an expression over its own coordinate, and at '
                f'{value!r} it evaluates to {evaluated!r}, which is not a '
                f'number. A bound states where the coordinate may be, in '
                f'{self.unit or "units"}.')
        return evaluated

    def place(self, node, value):
        """Move `node` about this joint, absolutely.

        A CLASS-declared joint's axis and anchor are already in the
        node's own frame -- there is nothing to carry them through --
        so `place` uses them exactly as they resolved. A SITE-declared
        joint's are in the DECLARING PARENT's frame instead, and are
        carried into the node's own by inverting its rest placement
        (`_carry`) before anything else runs -- the one branch this
        method takes on `_declared_at_site`. Drops whatever a previous
        binding of this joint applied, and places the operations as
        motion -- innermost, before every rest operation, whatever
        lifecycle phase is current.

        The whole placement goes in as ONE contiguous run at this
        joint's own slot: its index in `declared_joints(type(node))`,
        read straight off the per-class cache the enumerator already
        keeps. That is what makes the composition the declaration order
        of the class instead of the order the coordinates were bound in,
        and it is why re-binding one joint of several returns it to its
        own position rather than moving it outside its siblings.
        """
        from machinome.node.base import apply_joint_motion

        anchor = self.arguments(node)[1]
        axes = self.axes(node)
        points = self.carried_points(node, anchor)
        if self._declared_at_site:
            axes, points = self._carry(node, axes, points)
        self.clear(node)
        slot = list(declared_joints(type(node))).index(self.name)
        applied = apply_joint_motion(
            node,
            list(self.placement(node, value, *axes, *points)),
            slot)
        node.__dict__.setdefault('_joint_motion', {})[self.name] = applied

    def _carry(self, node, axes, points):
        """Each of `axes` and each of `points`, stated in the DECLARING
        PARENT's frame, in `node`'s own frame -- a SITE-declared joint
        only (`place` is the one caller).

        Motion composes innermost -- before the placement the parent's
        `render()` applied -- so a joint stated in the parent's frame
        has to be carried through the inverse of that rest placement,
        which is the `into_local` every arm in the catalogue writes by
        hand (`machinome.motion.couplings` never touches this: a joint
        moves a body, a relation moves a value). The rest placement is
        the node's non-motion operations composed in list order by
        premultiplication, through each operation's own `matrix()`: the
        framework's one seam for an operation's 4x4, which resolves its
        value through `as_number()` at access time.

        Deleted by cycle 2 as dead weight once every joint's frame was
        its own body's; restored here, unedited in its arithmetic and
        re-derived against the fixture cycle 2 pinned for the purpose
        (Thor's elbow, `tests/test_joints.py`'s `SiteFrameCarryTest`).
        """
        import numpy as np

        matrix = np.eye(4)
        for operation in node.operations:
            if getattr(operation, '_motion', False):
                continue
            try:
                matrix = operation.matrix() @ matrix
            except TypeError as failure:
                raise ValueError(
                    f"{_where(node)}: joint '{self.name}' cannot be placed, "
                    f"because the rest operation {operation.serialized!r} "
                    f"carries a value that is not a number "
                    f"({failure}). A site-declared joint's axis and anchor "
                    f"are stated in the declaring parent's frame and "
                    f"carried into the node's own by inverting that "
                    f"placement, so the placement has to be numeric; move "
                    f"the value into simulate().") from None
        inverse = np.linalg.inv(matrix)
        local_axes = []
        for axis in axes:
            carried = inverse[:3, :3] @ np.array(axis, dtype=float)
            carried = carried / np.linalg.norm(carried)
            local_axes.append(tuple(_snapped(float(value))
                                    for value in carried))
        local = []
        for point in points:
            if point is _OWN_PLACED_ORIGIN:
                local.append((0.0, 0.0, 0.0))
                continue
            placed = inverse @ np.array([point[0], point[1], point[2], 1.0])
            local.append(tuple(_snapped(float(value))
                               for value in placed[:3]))
        return tuple(local_axes), tuple(local)

    def clear(self, node):
        """Drop the operations the previous binding of this joint
        applied.

        Dropped by the MARK every one of them carries -- `_joint_slot`,
        this joint's own index in `declared_joints(type(node))`,
        stamped by `apply_joint_motion` and nothing else -- rather than
        by the objects `_joint_motion` recorded: `_sweep` drops tagged
        operations by animator identity between runs, and the test
        runner's checkpoint restore can replace the list wholesale, so
        the recorded objects are not dependable as a handle. The slot IS
        dependable: it lives on the operation itself and survives
        either kind of replacement.

        `_joint_motion` is still written by `place` as the record of
        what THIS binding applied -- nothing else in the framework reads
        it -- but it is no longer what removal depends on.
        """
        node.__dict__.get('_joint_motion', {}).pop(self.name, None)
        slot = list(declared_joints(type(node))).index(self.name)
        node.operations[:] = [
            operation for operation in node.operations
            if not (getattr(operation, '_motion', False)
                    and getattr(operation, '_joint_slot', None) == slot)]

    def carried_points(self, node, anchor):
        """The POINTS this joint's placement takes, in the node's OWN
        frame, the anchor first.

        A joint that declares further points -- an `Orbit`'s `carries`
        -- returns them here and receives them as the extra arguments of
        its `placement`, in the order returned.
        """
        return (anchor,)

    def axes(self, node):
        """The DIRECTIONS this joint's placement takes, in the node's
        OWN frame.

        One for every joint that turns or slides about a line, and the
        frame's own three for a joint that turns about all of them -- a
        `Free`. They arrive as the leading arguments of `placement`, in
        this order.
        """
        return (self.arguments(node)[0],)

    def placement(self, node, value, axis, *points):
        raise NotImplementedError


class _MateFreedom(Joint):
    """The one definition of what the two joint kinds a mate accepts as
    its freedom -- `Revolute` and `Prismatic` -- share and the others do
    not: `at` defaults to the one `_DEFAULT_ANCHOR` object, so
    `anchor_written` can tell a left-out anchor from a written
    `(0, 0, 0)` by identity (`machinome.motion.mates`). `axis` stays the
    first, required argument; `Revolute` alone makes it optional."""

    def __init__(self, axis, at=_DEFAULT_ANCHOR, range=None, unit=None):
        super().__init__(axis, at, range, unit)

    @property
    def anchor_written(self):
        """Whether `at` was written, even as `(0, 0, 0)`.

        When false, `at` reads the default `(0, 0, 0)`, which is not a
        point anyone stated: as a mate's freedom, the mate's anchor is
        then the moving frame's origin, not the moving child's."""
        return self.at is not _DEFAULT_ANCHOR


class Revolute(_MateFreedom):
    """A body turning about one line: `Revolute(axis, at, range, unit)`.

    Bound, it places `translate(-anchor)`, `rotate(value, axis)`,
    `translate(anchor)` in the node's own frame -- the two centring
    translations omitted entirely when the line runs through the node's
    placed origin, which is the case of a wheel on its own bearing.

    `axis` may be left out in exactly one place: as the FREEDOM of a
    mate, `hinge.on(pin, Revolute(range=...))`, where the moving frame
    supplies it by default, its `z` the axis and its origin the anchor
    (`machinome.motion.mates`); a freedom may instead state either, in
    numbers, in the moving child's own frame, and its axis and its range
    may each be one function of the assembly that states the mate.
    Anywhere else an axis-less `Revolute` is refused when the class is
    defined. `anchor_written` says whether `at` was written.
    """

    coordinate_kind = RotationalPort
    default_unit = 'deg'

    def __init__(self, axis=None, at=_DEFAULT_ANCHOR, range=None,
                 unit=None):
        super().__init__(axis, at, range, unit)

    def placement(self, node, value, axis, anchor):
        from machinome.node.operations import Rotation, Translation

        centred = any(abs(component) > _SNAP for component in anchor)
        operations = []
        if centred:
            operations.append(
                Translation([-component for component in anchor], node))
        operations.append(Rotation(value, list(axis), node))
        if centred:
            operations.append(Translation(list(anchor), node))
        return operations


class Prismatic(_MateFreedom):
    """A body sliding along one line: `Prismatic(axis, at, range, unit)`.

    Bound, it places one translation of `value` along the carried unit
    axis. `at` does not affect the placement -- a translation along a
    line is the same wherever the line is taken to pass -- and is
    carried as the declared position of the slide, for a reader and for
    a later exporter; left out, it is the body's own origin.

    `axis` is always stated. A `Prismatic` may also be the FREEDOM of a
    mate, `finger.origin.on(seat, Prismatic(axis=(0, 1, 0),
    range=(-11, 20)))`, sliding the moving child along that line in its
    own frame, by the rules a `Revolute` freedom follows save the axis
    (`machinome.motion.mates`): its axis and its range may each be one
    function of the assembly that states the mate, its `at` is three
    numbers, and left out the anchor is the moving frame's origin, which
    `anchor_written` tells apart from a written `(0, 0, 0)`.
    """

    coordinate_kind = TranslationalPort
    default_unit = 'mm'

    def placement(self, node, value, axis, anchor):
        from machinome.node.operations import Translation

        translation = []
        for component in axis:
            if component == 0:
                # A plain numeric zero, not `value * 0`: an expression
                # multiplied by zero would put $t-shaped noise in two of
                # the three slots of every slide.
                translation.append(0)
            elif component == 1:
                translation.append(value)
            else:
                translation.append(value * component)
        return [Translation(translation, node)]



def _orbit_frame(axis, anchor, carried):
    """The two vectors an orbit turns in, and the radius it derives.

    `axis` a unit direction, `anchor` a point on that line and `carried`
    the point of the body that travels round it, all three in ONE frame.
    Splits `carried - anchor` into its component ALONG the line and its
    component ACROSS it: `across` is the radius vector, `quarter` is
    that vector turned a quarter turn about the line (the axis crossed
    with it), and both have length `radius`. Rodrigues then gives the
    displacement of the carried point at an angle `t` as
    `(cos t - 1) * across + sin t * quarter` -- a pure translation,
    carrying no rotation at any angle.

    The along-the-line component is projected out, which is why WHICH
    point of the line `anchor` names does not change the placement.
    """
    reach = tuple(float(point) - float(base)
                  for point, base in zip(carried, anchor))
    along = sum(component * direction
                for component, direction in zip(reach, axis))
    across = tuple(component - along * direction
                   for component, direction in zip(reach, axis))
    quarter = (axis[1] * across[2] - axis[2] * across[1],
               axis[2] * across[0] - axis[0] * across[2],
               axis[0] * across[1] - axis[1] * across[0])
    radius = math.sqrt(sum(component ** 2 for component in across))
    return across, quarter, radius


class Orbit(Joint):
    """A point of a body carried round one line, the body's attitude
    left alone: `Orbit(axis, at, carries, range, unit)`.

    ``axis`` and ``at`` have the same meaning as on a revolute joint: a direction
    and a point ON the line, in the frame of whoever declares the joint.
    `carries` is the point of the BODY that travels round that line,
    stated in the SAME frame as ``axis`` / ``at`` when it is WRITTEN, and
    resolved the same way -- but its DEFAULT does not follow that rule
    (ADR-094's asymmetry, restated by the declaration-site-joint cycle):
    left unstated it is always the CHILD's own origin. Declared on the
    class, that is `(0, 0, 0)` in the body's own frame, with no sentinel
    and no reading of the placement -- cycle 2's own case, untouched.
    Declared at a SITE, the body's own origin is not a number until the
    body is placed, so a defaulted `carries` there resolves to the
    `_OWN_PLACED_ORIGIN` sentinel instead, and `place` supplies the
    literal `(0, 0, 0)` for it with no carry at all. Defaulting a SITE
    `carries` to the parent's origin instead -- following `at` -- would
    name a point that is not of the body, and with `at` also defaulted
    would always lie ON the line: OpenCycloid's four orbit joints, every one
    with both defaulted, are the measurement that settles it
    (evidence.md, task 2.1).

    The coordinate is ONE angle, and it is rotational, although the
    placement it produces is a single translation: what the coordinate
    measures is an angle round the line, so a relation into an orbit
    inverts exactly as a relation into a `Revolute` does.

    **The radius and the phase are derived, never declared.** How far
    the carried point stands from the line, and where on the circle it
    starts, are consequences of the point and the line; a project that
    may not write its bore centre as a literal can still write the
    joint. A carried point ON the line derives a radius of zero -- the
    body would not move -- and is refused at the first binding, naming
    the node, the joint, the line, the point and the radius.
    """

    coordinate_kind = RotationalPort
    default_unit = 'deg'

    def __init__(self, axis, at=(0, 0, 0), carries=None, range=None,
                 unit=None):
        super().__init__(axis, at=at, range=range, unit=unit)
        self.carries = carries

    def __repr__(self):
        return (f'<Orbit {self.name} axis={self.axis!r} at={self.at!r} '
                f'carries={self.carries!r}>')

    def resolve(self, node, values):
        axis, anchor, span = super().resolve(node, values)
        if self.carries is None:
            # Defaulted: the CHILD's own origin, always -- a class
            # joint reads that as the plain `(0, 0, 0)` of its own
            # frame; a site joint cannot, because the body is not
            # placed yet, so it resolves to the sentinel instead and
            # `place` supplies the literal once the carry (or its
            # absence, for a class joint) has run.
            carried = (0.0, 0.0, 0.0) if not self._declared_at_site \
                else _OWN_PLACED_ORIGIN
        else:
            carried = self._vector(node, values, self.carries, 'carries')
        return axis, anchor, span, carried

    def carried_points(self, node, anchor):
        return (anchor, self.arguments(node)[3])

    def placement(self, node, value, axis, anchor, carried):
        from machinome.math import cos, sin
        from machinome.node.operations import Translation

        across, quarter, radius = _orbit_frame(axis, anchor, carried)
        if radius <= _SNAP:
            frame = ('the declaring parent\'s' if self._declared_at_site
                     else 'this body\'s own')
            raise ValueError(
                f"{_where(node)}: joint '{self.name}' carries a point "
                f"that lies ON its own axis, so binding it would move "
                f"nothing. In the node's own frame the axis is {axis} "
                f"through the anchor {anchor}, the carried point is "
                f"{carried}, and the radius they derive is {radius}. An "
                f"orbit's radius and phase are derived from a point and "
                f"a line, never declared, so name a point of the body "
                f"off that line with carries=, in {frame} frame.")

        # The framework's own DEGREE trigonometry: numeric for a plain
        # binding, and for a symbolic one the expression language's
        # builtins `cos` and `sin`, which the parity corpus covers and the
        # viewer already evaluates (ADR-022). No new operation kind, and no
        # document key.
        turned = cos(value) - 1
        swept = sin(value)
        translation = []
        for reach, quarter_reach in zip(across, quarter):
            terms = []
            if abs(reach) > _SNAP:
                terms.append(turned * reach)
            if abs(quarter_reach) > _SNAP:
                terms.append(swept * quarter_reach)
            if not terms:
                # A plain numeric zero, not an expression multiplied by
                # zero: the reason `Prismatic` does this. A component
                # the circle does not reach would otherwise carry
                # $t-shaped noise in every orbit's published document.
                translation.append(0)
            elif len(terms) == 1:
                translation.append(terms[0])
            else:
                translation.append(terms[0] + terms[1])
        return [Translation(translation, node)]


class _BoundCoordinates:
    """What reading a joint that owns SEVERAL coordinates on an instance
    yields: a view of that node's own slots, one per coordinate.

    `chassis.pose.roll` is the coordinate's `BoundPort`, exactly as
    `wheel.turn` is a `Revolute`'s, and `chassis.pose.roll = 12` binds
    it through the one binding path every other coordinate is bound
    through and re-places the body. Holds nothing itself: the values
    live in the node's own port slots, so the view is built per read and
    two of them are interchangeable.
    """

    def __init__(self, joint, node):
        object.__setattr__(self, '_joint', joint)
        object.__setattr__(self, '_node', node)

    def _port(self, attribute):
        joint = object.__getattribute__(self, '_joint')
        return joint.coordinates.get(f'{joint.name}.{attribute}')

    def __getattr__(self, attribute):
        if attribute.startswith('_'):
            raise AttributeError(attribute)
        port = self._port(attribute)
        if port is None:
            raise AttributeError(_no_such_coordinate(
                object.__getattribute__(self, '_joint'), attribute))
        return port.__get__(object.__getattribute__(self, '_node'))

    def __setattr__(self, attribute, value):
        port = self._port(attribute)
        if port is None:
            raise AttributeError(_no_such_coordinate(
                object.__getattribute__(self, '_joint'), attribute))
        joint = object.__getattribute__(self, '_joint')
        node = object.__getattribute__(self, '_node')
        bind(port.__get__(node), value)
        # Any of the six changing re-places the WHOLE joint, from
        # whatever the others hold: that is what makes six coordinates
        # one joint rather than six, and it is why the composition never
        # depends on the order they were bound in.
        joint.place(node, None)

    def __repr__(self):
        joint = object.__getattribute__(self, '_joint')
        node = object.__getattribute__(self, '_node')
        return (f'<{type(joint).__name__} {joint.name} of '
                f'{getattr(node, "name", node)}: '
                f'{", ".join(sorted(joint.coordinates))}>')


def _no_such_coordinate(joint, attribute):
    return (f"'{joint.name}' owns no coordinate '{attribute}'. "
            f"{type(joint).__name__} owns "
            f"{', '.join(coordinates_of(joint))}, and each is reached "
            f"by its own name.")


class Free(Joint):
    """The six freedoms of a body with no parent to be jointed to:
    `Free(at, angle_unit, length_unit)`.

    A walking robot's chassis, a floating platform, anything whose pose
    against the world is STATED rather than constrained. MuJoCo's `free`
    and Modelica's `Joints.FreeMotion` are one element each, and so is
    this: ONE declaration owning SIX coordinates -- `roll`, `pitch` and
    `yaw` about the declaring body's own REST FRAME's three directions,
    and `x`, `y` and `z` along them -- reached as attributes of the
    joint read on an instance::

        class Chassis(AssemblyNode):
            pose = Free()

        chassis.pose.roll = 12.0
        chassis.pose.z = 165.0

    `angle_unit` labels the three angles and `length_unit` the three
    translations, each a `units.label.Label`; left out, or `None`, they
    are `'deg'` and `'mm'`. A label is printed and never converted.

    Each of the six is an ordinary coordinate: bindable by assignment,
    nameable at either end of `drives`, readable by a driver or an
    expression, reported by `declared_ports`. What differs is the NAME
    it is reached by. **The naming rule:** a joint owning ONE coordinate
    names it after the joint; a joint owning SEVERAL names each
    `<joint name>.<coordinate name>` -- `pose.roll`. That one string is
    the port's name, the enumerator's key and the tail of a relation
    path, and there is no second spelling. It is not a Python
    identifier, so it is deliberately NOT a wiring keyword: such a
    coordinate is reached by assignment, by relation, and by a driver or
    an expression.

    **The composition is fixed by the contract**, innermost first, about
    the carried anchor::

        R(roll, x) . R(pitch, y) . R(yaw, z) . T(x, y, z)

    -- the roll closest to the body and the translation outermost, which
    as a matrix product acting on a point of the body is
    `T . Rz(yaw) . Ry(pitch) . Rx(roll)`. That is what the hexapod's
    chassis applies by hand and what its `_to_chassis` inverts for every
    leg solution in the model. The three directions are the DECLARING
    BODY's own rest frame's, literally `(1, 0, 0)`, `(0, 1, 0)` and
    `(0, 0, 1)` -- fixed directions the rotations turn ABOUT rather than
    axes that turn with each other, so the three angles are an extrinsic
    x-y-z sequence -- the same rotation the aircraft convention states
    as intrinsic yaw, then pitch, then roll. The translation, being the
    OUTERMOST operation of the joint's own run, displaces along those
    SAME rest-frame directions rather than along whatever the rotations
    have just turned. Gimbal lock at `pitch = +-90` is real and
    inherited; `Spherical`, when it exists, is the quaternion-valued
    one.

    No `axis`: a free body turns about three directions, and they are
    the frame's own rather than an author's choice. No `range`: a
    floating body has no travel to bound. An UNBOUND coordinate places
    nothing -- no rotation, a plain zero offset -- while still reading
    as unbound, which is the rule every joint already obeys, stated per
    coordinate because a free joint's placement runs while some of its
    coordinates are unbound. The hexapod binds four of the six.
    """

    # The six, in the order they are declared, applied and reported.
    # The unit each carries is the declaration's own label for that
    # domain: with coordinates in two domains, one `unit` cannot serve.
    _ROTATIONS = ('roll', 'pitch', 'yaw')
    _TRANSLATIONS = ('x', 'y', 'z')

    # The labels the six carry when the declaration states none. `None` in
    # the signature stands for them, so a unit left out is never taken for
    # an author's string.
    default_angle_unit = 'deg'
    default_length_unit = 'mm'

    def __init__(self, at=(0, 0, 0), angle_unit=None, length_unit=None,
                 **refused):
        if refused:
            raise TypeError(
                f"Free() takes at=, angle_unit= and length_unit=, and "
                f"nothing else; got {', '.join(sorted(refused))}=. A free "
                f"body turns about the three directions of the frame it is "
                f"stated in, so it declares no axis, and it has no travel to "
                f"bound, so it declares no range.")
        _declared(self, 'angle_unit', angle_unit, self.default_angle_unit)
        _declared(self, 'length_unit', length_unit, self.default_length_unit)
        if angle_unit is None:
            angle_unit = self.default_angle_unit
        if length_unit is None:
            length_unit = self.default_length_unit
        self.axis = None
        self.at = at
        self.range = None
        self.angle_unit = angle_unit
        self.length_unit = length_unit
        self.unit = None
        self.name = None
        self.owner = None
        self._declared_at_site = False
        # No `coordinate`: reading one off a `Free` is an AttributeError
        # rather than a wrong answer, and the three in-framework readers
        # of that seam all know about `coordinates` instead.
        self.coordinates = {}
        for short in self._ROTATIONS:
            self.coordinates[short] = RotationalPort(unit=angle_unit)
        for short in self._TRANSLATIONS:
            self.coordinates[short] = TranslationalPort(unit=length_unit)

    ##############################################
    # Declaration

    def __set_name__(self, owner, name):
        self._refuse_shadowing(owner, name)
        self.name = name
        self.owner = owner
        if not self._declared_at_site:
            # The two checks that need the DECLARING CLASS. A SITE
            # joint's own `__set_name__` cannot serve: `_specialize`
            # fires it against the specialized CHILD class, which is not
            # the declarer and holds neither the sibling children nor
            # the drivers a read may name. `ChildDeclaration.__set_name__`
            # runs them there instead, where `owner` IS the declarer.
            self.check_bound_reads(owner)
        # The naming rule, applied where a one-coordinate joint names
        # its single coordinate after itself.
        self.coordinates = {
            f'{name}.{short}': port
            for short, port in self.coordinates.items()}
        for full, port in self.coordinates.items():
            port.name = full
            port.owner = owner

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return _BoundCoordinates(self, instance)

    def __set__(self, instance, value):
        raise AttributeError(
            f"'{self.name}' of {type(instance).__name__} owns "
            f"{len(self.coordinates)} coordinates and cannot be bound as "
            f"one value: it owns {', '.join(coordinates_of(self))}. Bind "
            f"one of them -- {type(instance).__name__.lower()}."
            f"{self.name}.{self._ROTATIONS[0]} = {value!r} -- or state a "
            f"relation into it.")

    def __getattr__(self, attribute):
        """A class-body read of one coordinate: `pose.roll.drives(...)`
        on the class declaring the joint."""
        if attribute.startswith('_'):
            raise AttributeError(attribute)
        coordinates = self.__dict__.get('coordinates') or {}
        name = self.__dict__.get('name')
        found = coordinates.get(f'{name}.{attribute}' if name else attribute)
        if found is None:
            raise AttributeError(_no_such_coordinate(self, attribute))
        return found

    def __repr__(self):
        return f'<Free {self.name} at={self.at!r}>'

    ##############################################
    # Arguments

    def resolve(self, node, values):
        """A `Free` resolves an `at` and nothing else: no axis to
        normalize and no range to order."""
        return None, self._vector(node, values, self.at, 'at'), None

    def axes(self, node):
        """The literal three unit directions, `place` reads whichever
        way `_declared_at_site` says: a class-declared `Free` takes
        them as its OWN rest frame's three, with nothing carried; a
        site-declared one hands them to the carry, which turns them
        into the DECLARING PARENT's x-hat, y-hat and z-hat as read in
        the child's own frame -- the other reading of a floating base
        cycle 2 left open (its design, "whether `Free`'s three
        translational coordinates should float against the body's own
        frame or against the parent's"), given its own spelling here
        without overturning cycle 2's choice for the class-declared
        form."""
        return ((1, 0, 0), (0, 1, 0), (0, 0, 1))

    ##############################################
    # Placement

    def placement(self, node, value, x_axis, y_axis, z_axis, anchor):
        """The run, in list order -- which is application order,
        innermost first, because the composition premultiplies.

        `value` is ignored: a free joint is re-placed in full from the
        values its six coordinates hold, whichever of them was just
        bound.
        """
        from machinome.node.operations import Rotation, Translation

        bound = {short: self.coordinates[f'{self.name}.{short}']
                 .__get__(node)._value
                 for short in self._ROTATIONS + self._TRANSLATIONS}
        centred = any(abs(component) > _SNAP for component in anchor)
        operations = []
        if centred:
            operations.append(
                Translation([-component for component in anchor], node))
        for short, axis in zip(self._ROTATIONS, (x_axis, y_axis, z_axis)):
            if bound[short] is None:
                # An unbound coordinate places nothing: the rule an
                # unbound `Revolute` obeys by never being placed at all,
                # stated per coordinate because this placement runs
                # while some of the six are unbound.
                continue
            operations.append(Rotation(bound[short], list(axis), node))
        if centred:
            operations.append(Translation(list(anchor), node))
        offset = self._offset(bound, (x_axis, y_axis, z_axis))
        if offset is not None:
            operations.append(Translation(offset, node))
        return operations

    def _offset(self, bound, axes):
        """The one translation, or None when none of the three
        translational coordinates is bound.

        Each bound coordinate is a displacement along the rest-frame
        direction of its own name -- the way a `Prismatic`'s value runs
        along its own declared axis -- so a body whose parent turned it
        still floats against its OWN rest frame. A component no bound
        coordinate reaches is a plain numeric `0` rather than an
        expression multiplied by zero, for the reason a `Prismatic`'s
        is: two of the three slots of every floating body's published
        document would otherwise carry $t-shaped noise.
        """
        if all(bound[short] is None for short in self._TRANSLATIONS):
            return None
        offset = []
        for index in range(3):
            terms = []
            for short, axis in zip(self._TRANSLATIONS, axes):
                value = bound[short]
                component = axis[index]
                if value is None or component == 0:
                    continue
                terms.append(value if component == 1 else value * component)
            if not terms:
                offset.append(0)
                continue
            total = terms[0]
            for term in terms[1:]:
                total = total + term
            offset.append(total)
        return offset


##############################################
# Enumeration

def coordinates_of(joint):
    """The names of the coordinates `joint` owns, in declaration order.

    The one name each of them answers to: the joint's own for a joint
    that owns one, and `<joint>.<coordinate>` for each of a joint that
    owns several. What a refusal lists, and what a consumer reads a
    joint's freedoms by.
    """
    return tuple(joint.coordinates)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _sized_any(value):
    """Whether `value` is a sized sequence, so `reads=` can take one
    reference bare as well as a tuple of them."""
    try:
        len(value)
    except TypeError:
        return False
    return True


def _sized(value, length):
    try:
        return len(value) == length
    except TypeError:
        return False


# Per-class cache of the declaration scan, exactly as
# `declared_drivers_of` keeps one: class attributes do not change at
# runtime, and a render asks this question for every node of the tree.
_declared_cache = {}



def axisless_refusal(kind, where):
    """The message refusing a joint of class `kind` written without an
    axis where it may not be: a `Revolute` anywhere but as a mate's
    freedom, any other kind anywhere. `where` names the declaration the
    author wrote -- the class and the joint, the declaring class and the
    site, or the assembly and the mate -- and is built by the caller
    (OpenSpec change ``name-what-is-refused``). The kind is told by its
    class, never by the spelling of its name (ADR-166)."""
    if issubclass(kind, Revolute):
        return (
            f"{where} is a Revolute without an axis. An axis may be left "
            f"out only in a mate's freedom -- moving.on(fixed, "
            f"Revolute(...)) -- where the moving frame supplies it; "
            f"everywhere else a joint states the line it turns about: "
            f"Revolute(axis=(x, y, z), ...).")
    name = kind.__name__
    article = 'an' if name[:1] in 'AEIOU' else 'a'
    # A `Prismatic` is the one other kind a mate takes as its freedom,
    # and there too it states its axis (ADR-151).
    freedom = (", a mate's freedom included" if issubclass(kind, Prismatic)
               else '')
    return (
        f"{where} is {article} {name} without an axis. {article.title()} "
        f"{name}'s axis is required everywhere{freedom}: "
        f"{name}(axis=(x, y, z), ...). Only a Revolute may leave its axis "
        f"out, and only as a mate's freedom, where the moving frame "
        f"supplies it.")


def resolved_operand(node, operand, argument, refusal):
    """`operand` evaluated against `node`'s own resolved parameters: a
    number stays a number, a parameter token or a formula over tokens
    becomes one. Anything that does not resolve is `refusal(argument,
    detail)`, which the caller raises -- a joint names itself, a frame
    (`machinome.node.frames`) names itself."""
    from machinome.parameters import evaluate

    values = node.__dict__.get('_parameters', {})
    try:
        return evaluate(operand, values)
    except Exception as failure:
        raise refusal(
            argument,
            f'{operand!r} does not resolve against this instance '
            f'({type(failure).__name__}: {failure})') from None


def resolved_vector(node, declared, argument, refusal):
    """`declared` as three plain numbers: THE argument rule a joint's
    `axis`, `at` and `carries` follow, and a frame's `at`, `z` and `x`.

    The whole argument may be a CALLABLE of one argument, called
    with the realized node: the case of a position that comes out
    of a library object the node builds from its parameters rather
    than out of a formula in the dimension algebra. Anything else is
    a sequence whose components are numbers, tokens or derived
    formulas. A failure is `refusal(argument, detail)`, raised.
    """
    if callable(declared):
        try:
            declared = declared(node)
        except Exception as failure:
            raise refusal(
                argument,
                f'the callable raised {type(failure).__name__}: '
                f'{failure}') from None
    if isinstance(declared, (str, bytes)) or not _sized(declared, 3):
        raise refusal(argument, f'{declared!r} is not three components')
    components = []
    for component in declared:
        value = resolved_operand(node, component, argument, refusal)
        if not _is_number(value):
            raise refusal(argument, f'component {value!r} is not a number')
        components.append(float(value))
    return tuple(components)


def declared_joints(node_class):
    """Every joint declared on `node_class`, by name, in DECLARATION
    order -- which is the order they COMPOSE in: the first declared is
    applied closest to the body and the last declared is outermost, so
    a class body read from top to bottom reads a machine from the body
    outward.

    Reads the class dictionaries directly, so nothing is instantiated:
    a consumer can read a mechanism's freedoms, and how they stack, off
    the class alone.

    The walk is base-first -- `reversed(node_class.__mro__)`, the MRO's
    own linearization -- so a base class's joints come before the
    subclass's, a class body's joints arrive in the order they were
    written (PEP 520), and a subclass redeclaring an inherited joint
    reuses its key and therefore KEEPS the base's position while taking
    its own axis, anchor, range and unit. That is not an accident of the
    implementation to be tidied later: this order is what the framework
    composes by, so a refactor that changed the walk would change where
    every machine's parts are.
    """
    cached = _declared_cache.get(node_class)
    if cached is None:
        found = {}
        for klass in reversed(node_class.__mro__):
            for name, value in vars(klass).items():
                if isinstance(value, Joint):
                    found[name] = value
        cached = _declared_cache[node_class] = found
    return cached


def resolve_declared_joints(node):
    """Resolve every CLASS-declared joint argument of `node` against the
    instance.

    Called by the node constructor once the instance's parameters are
    resolved and its `check()` has run, and before any child is
    realized, so an argument that cannot resolve names the class, the
    joint and the argument at the earliest point a value could be wrong
    and a refused instance has realized nothing.

    A SITE-declared joint is skipped here on purpose: `node` is the
    joint's OWNER on the class-declared path (the frame it resolves
    against), but a site joint resolves against the DECLARING PARENT,
    which does not exist yet inside this node's own constructor -- the
    parent is still building this very child. `ChildDeclaration.realize`
    resolves it instead, immediately after this child is constructed,
    against the parent it already has (`machinome.node.declarative`).

    A joint a MATE installed from a freedom stating a function of the
    assembly is skipped for the same reason: the function is called
    with that assembly, which is still building this child, and
    `ChildDeclaration.realize` resolves the joint once this child exists
    (`machinome.motion.mates.resolve_freedom_functions`). A mate whose
    freedom states numbers or nothing installs an ordinary class joint,
    resolved here.
    """
    joints = declared_joints(type(node))
    if not joints:
        return
    values = node.__dict__.get('_parameters', {})
    resolved = node.__dict__.setdefault('_joint_arguments', {})
    for name, joint in joints.items():
        if joint._declared_at_site or joint._resolved_by_mate:
            continue
        resolved[name] = joint.resolve(node, values)


def re_place_declared_joints(node):
    """Re-place every joint `node` declares from the values its own
    coordinates hold: clear a joint whose coordinates are not all
    bound, place it otherwise.

    The one rule for making a node's placement agree with what its
    coordinates state, wherever that agreement has to be re-established
    rather than produced fresh by a binding -- `CoordinateDelivery.
    restore` (`machinome.node.assembly`) uses it to undo a refused
    `set_state`, and the test runner's checkpoint restore
    (`machinome.manager.test`) uses it to make a restored child's
    placement agree with the coordinates its content restore left
    behind. Both callers otherwise wrote this loop by hand; stated once
    here, it is the joint capability's own rule rather than a copy each
    caller has to keep in step with `Free`'s arity.
    """
    for joint in declared_joints(type(node)).values():
        held = [get_coordinate(node, name)._value
                for name in joint.coordinates]
        if any(value is None for value in held):
            joint.clear(node)
        else:
            joint.place(node, held[0] if len(held) == 1 else None)
