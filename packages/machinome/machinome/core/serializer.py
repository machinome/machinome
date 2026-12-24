# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The common versioned node-tree document serializer.

Export and published build snapshots have one observable node schema while
their rigid-model paths remain producer-owned: export maps models into a
portable copied ``models/`` tree, whereas a build maps them relative to its
published root.  Keeping that difference in a supplied mapper makes the tree
walk itself one source of truth without making builds portable by accident.

Every document is of one form and declares one version,
``DOCUMENT_VERSION``: the tree, whose pose expressions are written over
the BANK -- every declared driver and state bound to a symbolic token of
its own qualified id (``symbolic_document``), never through ``set_state``,
whose numbers-only contract is what keeps a bound pose a pure function of
numbers -- with the memory the machine keeps and the clock where a motor
moves a part, a figure listing its ``bones``, which such expressions
turn, and each of its parts naming under ``skin`` the file of the mesh
they bend; the ``drivers`` and ``states`` tables, which publish each
qualified id's declared metadata (``range`` presentation only, never a
clamp); the ``instructions`` table, what the machine can be TOLD; the
``bindings`` table (ADR-080), each subexpression that repeats across the
document published once, named, and referenced in place; the ``machine``
object, what compile time decided about the machine; and the ``places``
table, where each joint coordinate of the tree stands. A
consumer that cannot read this version refuses the document by name and
renders nothing.
"""

from contextlib import contextmanager

from machinome.core.expressions import bind_expressions
from machinome.expression_graph import floored_remainders, symbolic
from machinome.node.figure import (
    Figure, bends, bones_document, skin_file, skin_mtime,
)
from machinome.node.qualified import (
    DriverToken, declared_drivers_of, driver_id, drive_tree,
)
from machinome.simulation.enumeration import tree_declares_drivers
from machinome.units.label import _published


DOCUMENT_FORMAT = 'machinome-export'

#: The version every document declares: one form for every machine, its
#: `machine` object carrying the machine's commits, bounds, rates and
#: plays, and its clock the free name `time`; a figure's entry carries its
#: `bones` and its parts' the `skin` they bend.
DOCUMENT_VERSION = 18


_MISSING = object()


@contextmanager
def symbolic_drivers(node):
    """Serialize ``node`` in symbolic driver mode, then restore it.

    Yields ``{qualified_id: declaration}`` for every driver in the tree.
    The instruction half of the same walk is available through
    ``symbolic_document``; this name stays for a caller that only wants
    the drivers.
    """
    with symbolic_document(node) as (declarations, _):
        yield declarations


@contextmanager
def symbolic_document(node, machine=None, travel=True):
    """Serialize ``node`` in symbolic driver mode, then restore it.

    Yields ``(declarations, instructions)``: ``{qualified_id:
    declaration}`` for every driver in the tree, with each one bound to a
    token whose string is its own id, with ordinary arithmetic preserving
    graph references until publication; and
    ``{qualified_name: (path, instruction)}`` for every instruction the
    same descent found.  The mode binds ALL the drivers -- never a subset,
    so no render can find a hole -- and afterwards restores exactly the
    snapshot each node held and re-renders under it, so a caller that had a
    numeric pose still has one.

    ``machine``, the tree's compiled machine, poses what the machine keeps
    memory for: each part a ``rate=`` relation moves at its position plus
    what the rate has carried by now -- an expression over the bank, the
    memory and the clock -- and each follower of a ``Play`` where the play
    holds it, over its source and the memory. ``travel=False`` leaves out
    what a rate has carried, so the tree reads what a part's POSITION
    reads: an input read only by a rate law moves no part at once.

    A tree that declares no drivers is not walked at all: it has nothing to
    bind, and a walk would render it for no reason.  Its document carries
    two empty tables -- including the instruction one, because an
    instruction moves a driver and a tree with no drivers has nothing for
    one to move.
    """
    if not tree_declares_drivers(node):
        yield {}, {}
        return

    previous = {}
    instructions = {}
    motors = machine.carried_by_rates() if machine is not None and travel \
        else ()
    plays = machine.held_by_plays() if machine is not None else ()

    def remember(target):
        if id(target) not in previous:
            previous[id(target)] = (target, dict(target._states))

    def symbolic(target, path, name, declaration):
        remember(target)
        return DriverToken(driver_id(path, name))

    def collect(target, path, children):
        for name, instruction in getattr(target, 'instructions', {}).items():
            instructions['.'.join(path + (name,))] = (path, instruction)
    # Each follower's own binding, put back as it was found.
    bound = [(end.slot, getattr(end.slot, '_value', None),
              getattr(end.slot, 'binder', None),
              getattr(end.slot, '_enum_marker', None))
             for end, _held, _binder in plays]
    try:
        for law, carried in motors:
            law.carried = carried
        for end, held, binder in plays:
            end.bind(held, binder)
        declarations = drive_tree(node, symbolic, collect)
        yield declarations, instructions
    finally:
        for law, _carried in motors:
            law.carried = 0.0
        for slot, value, binder, marker in bound:
            slot._value = value
            slot.binder = binder
            slot._enum_marker = marker
        for target, states in previous.values():
            target._states.clear()
            target._states.update(states)
        # Re-render under the restored snapshot: an operation holds the
        # value its render computed, so nothing else would drop the tokens.
        # Unless the prior binding had holes -- a tree nobody bound could
        # not be rendered before this either, and inventing a value to
        # re-render it with is exactly what the unbound contract forbids.
        # Its stale operations are swept by whatever renders it next.
        if all(name in states
               for target, states in previous.values()
               for name in declared_drivers_of(type(target))):
            drive_tree(node, lambda target, path, name, declaration:
                       target._states[name])


def drivers_table(declarations):
    """The document's ``drivers`` table: each qualified id's declaration.

    ``dtype`` is published by name because a document is JSON and a Python
    type is not, and ``unit``, a label, as its text; everything else
    travels verbatim.  A declaration's
    ``range`` is carried for presentation only -- nothing in the framework
    or the viewer clamps to it -- and is carried in the DESIGN units it
    was declared in, beside a ``default`` that is native.  The producer
    deliberately does not convert it: a client that received one reading
    of a scaled driver's bounds could not tell which one it was, while a
    client holding both the range and the ``scale`` converts once, exactly
    as ``Driver.native`` converts an instruction target.
    """
    return {
        identifier: {
            'default': declaration.default,
            'range': (list(declaration.range)
                      if declaration.range is not None else None),
            'unit': _published(declaration.unit),
            'dtype': (declaration.dtype.__name__
                      if declaration.dtype is not None else None),
            'scale': declaration.scale,
        }
        for identifier, declaration in sorted(declarations.items())
    }


def states_table(states):
    """The document's ``states`` table: each declared state's qualified
    id and its declaration, under exactly ``drivers_table``'s rules.

    A ``State`` takes exactly ``Driver``'s five fields with exactly
    their meanings, so the two tables follow ONE rule and this delegates
    rather than restating it: ``default`` NATIVE, ``range`` in DESIGN
    units and never a clamp, ``dtype`` by name because a document is
    JSON, ``unit`` as its text, ``scale`` verbatim, keys sorted.

    They are TWO tables and not one, and the SPLIT is the handle rule:
    every key of ``drivers`` is an input a person may move, and no key
    of ``states`` ever is -- a state is written by the machine at an
    event, ``move`` naming one is refused by name, and one table with a
    ``kind`` field would put that mistake one field-read away.
    """
    return drivers_table(states)


def instructions_table(instructions):
    """The document's ``instructions`` table: what the machine can be told.

    ``instructions`` is what ``symbolic_document`` collected --
    ``{qualified_name: (declaring path, instruction)}``.  A declaration
    names its targets class-locally (``{'motor': 0.0}``), so the declaring
    node's path is what turns them into targets on ``x_axis.motor``: the
    same qualification, through the same ``driver_id``, that keyed the
    driver table, so a client resolves a target against a declared driver
    by string equality rather than by two schemes agreeing.

    EVERY declared instruction travels, each entry carrying exactly one
    of ``targets`` (where the drivers land) and ``by`` (how far they
    travel from where they stand), both keyed by qualified driver id and
    both in DESIGN units, verbatim, beside ``duration`` in seconds. The
    conversion to native state belongs to the driver declaration -- the
    one place that knows what a native unit is worth -- and happens once,
    in the client, exactly as ``Driver.native`` performs it.
    """
    table = {}
    for name, (path, instruction) in sorted(instructions.items()):
        if instruction.targets is not None:
            stated = {'targets': {driver_id(path, target): value
                                  for target, value
                                  in instruction.targets.items()}}
        else:
            stated = {'by': {driver_id(path, target): value
                             for target, value in instruction.by.items()}}
        table[name] = dict(stated, duration=instruction.duration)
    return table


def _is_choice(color):
    """Whether a published `color` is a look chosen by state,
    `{when, on, off}`; a look object has `base_color` instead."""
    return isinstance(color, dict) and 'when' in color


class _Slot:
    """One rewritable expression location inside a serialized document:
    an operation's angle or one translation component, or a flexible
    leaf's one ``params`` entry."""

    __slots__ = ('container', 'key')

    def __init__(self, container, key):
        self.container = container
        self.key = key

    def get(self):
        return self.container[self.key]

    def set(self, value):
        self.container[self.key] = value


def _collect_slots(root, slots):
    if _is_choice(root.get('color')):
        slots.append(_Slot(root['color'], 'when'))
    for operation in root['operations']:
        if operation[0] == 'r':
            slots.append(_Slot(operation, 1))
        else:
            translation = operation[1]
            for index in range(len(translation)):
                slots.append(_Slot(translation, index))
    if 'flexible' in root:
        params = root['flexible']['params']
        for key in params:
            slots.append(_Slot(params, key))
    for bone in root.get('bones', ()):
        for turn in bone.get('turns', ()):
            slots.append(_Slot(turn, 1))
    for child in root.get('children', ()):
        _collect_slots(child, slots)


def _collect_machine_slots(machine, slots):
    """Every expression location the machine's published block carries: a
    commit's event level and its laws, and a compiled constraint's
    chain, its bound, its jump plan's skeleton and each of its jumps'
    level quantities; a rate's position, its rate, its travel and each of
    its switches' levels.

    A NUMERIC bound is a number and not an expression, so it is not a
    slot; the binding pass would pass it through untouched either way,
    and not collecting it says so.
    """
    for commit in machine['commits']:
        slots.append(_Slot(commit['at'], 'level'))
        for index in range(len(commit['law'])):
            slots.append(_Slot(commit['law'], index))
    for bound in machine['bounds']:
        slots.append(_Slot(bound, 'value'))
        if not isinstance(bound['bound'], (int, float)):
            slots.append(_Slot(bound, 'bound'))
        plan = bound['plan']
        if plan is None:
            continue
        slots.append(_Slot(plan, 'skeleton'))
        for jump in plan['jumps']:
            slots.append(_Slot(jump, 'level'))
    for rate in machine['rates']:
        if rate['position'] is not None:
            slots.append(_Slot(rate, 'position'))
        slots.append(_Slot(rate, 'rate'))
        slots.append(_Slot(rate, 'travel'))
        for switch in rate['switches']:
            slots.append(_Slot(switch, 'level'))


def part_places(node):
    """``{qualified id: place}`` for every joint coordinate of ``node``'s
    tree, by the name the model gives the part (``carriage.travel``).

    Called inside ``symbolic_document``, once the tree is serialized, so a
    place is the expression over the bank its part is drawn at, a motor's
    part and a play's follower among them, in the coordinate's own unit;
    or a number, where nothing moves the part. A joint nothing gives a
    value to stands nowhere, and is left out.
    """
    from machinome.motion.ports import get_coordinate
    from machinome.simulation.solving import qualified_coordinates

    found = {}
    for identifier, (owner, name) in qualified_coordinates(node).items():
        place = get_coordinate(owner, name)._value
        if place is not None:
            found[identifier] = place
    return found


def bind_document(root, driver_ids, machine=None, places=None):
    """Publish each subexpression that repeats across ``root``'s operation
    and flexible ``params`` expressions, and the turns of its figures'
    bones, once, named, and rewrite every occurrence to reference it in
    place (ADR-080).

    ``driver_ids`` is every qualified id the document's expressions may
    read -- the ``drivers`` table's keys, and the states and minted names
    of a machine beside them -- so a minted name can never collide with
    one (design.md D4).

    ``machine``, when given, is the machine's published block, whose own
    expression slots are compiled in the SAME pass: the whole document
    shares one table, so a subexpression a COMMIT LAW shares with the
    pose expression that displays it is published once and nothing
    anywhere carries producer-local ``let(...)`` syntax.

    ``places``, when given, is the ``places`` table, rewritten in place
    AFTER all of those: a place is nearly always a subexpression one of
    them holds, so it is written with the names they already share, what
    only places share is named at the table's end, and nothing else of the
    document is another text for its being there.

    Returns the ordered ``bindings`` list: ``[]`` when nothing in the tree
    repeats, in which case ``root`` is left untouched and the caller omits
    the ``bindings`` key entirely, publishing the byte-identical document
    it always has.
    """
    slots = []
    _collect_slots(root, slots)
    after = [_Slot(places, part) for part in places or ()]
    # What poses the tree is Python the simulation calls with numbers, and
    # the machine's own expressions were written as it computes them.
    posed = [(slot, node) for slot in slots + after
             if (node := symbolic(slot.get())) is not None]
    for (slot, _node), node in zip(
            posed, floored_remainders([node for _slot, node in posed])):
        slot.set(node)
    if machine is not None:
        _collect_machine_slots(machine, slots)
    rewritten, bindings, _warnings = bind_expressions(
        [slot.get() for slot in slots], driver_ids,
        [slot.get() for slot in after])
    for slot, text in zip(slots + after, rewritten):
        slot.set(text)
    return bindings


def compiled_program(node):
    """``(None, None)``: no machine compiles a program, and no document
    publishes one. The browser viewer's capture stage still asks, and
    passes the answer back to `document_body`, until the document's one
    form replaces the question."""
    return None, None


def compiled_machine(node):
    """``(compiled machine, rest bank)`` of any root: every document
    carries its machine.

    The ONE place in the producers that imports the machine's compile,
    so importing the serializer loads none of it (capability
    ``cli-startup-cost``).
    """
    from machinome.simulation.executor import machine_of

    return machine_of(node)


def machine_block(machine, initial):
    """The document's ``machine`` object: what compile time decided
    about the machine, with its expression slots still native graphs for
    ``bind_document`` to compile with the tree's."""
    return machine.published(initial)


class MachineDocumentError(ValueError):
    """A document body assembled WITHOUT its compiled machine: a
    producer error, not a model error."""


def _refuse_an_uncompiled_machine(node, machine):
    """Refuse a document body assembled without its compiled machine,
    naming the root class.

    Placed in ``document_body`` -- the one function EVERY document
    producer passes through -- rather than in ``symbolic_document``,
    which a browser-rendered snapshot bypasses entirely: a capture bakes
    one instant and has nothing symbolic to bind, so it stages its
    document straight from here. Every document carries its machine, so
    a producer that reached a body without one, by a route nobody
    re-checked, is stopped here rather than publishing pose expressions
    reading free names nothing resolves.
    """
    if machine is not None:
        return
    raise MachineDocumentError(
        f'a document body of {type(node).__name__} was assembled without '
        f'its compiled machine. Every document carries the machine it '
        f'describes, which is what a consumer binds the tree\'s free names '
        f'through. This is a PRODUCER error: call compiled_machine(node) '
        f'and pass the machine as machine=.')


def document_body(node, root, drivers, instructions, program=None,
                  initial=None, controls=None, machine=None, app=None,
                  places=None):
    """Everything a published document carries except the two keys a
    producer owns -- the model paths it resolves in ``root``, and
    ``pieces``.

    One place, so the producers that share this walk cannot disagree
    about what they just emitted. ``root``'s expressions are rewritten in
    place by the binding pass.

    ``program`` is always ``None``: no machine compiles a program, and a
    program given is refused. ``initial`` is the machine's rest bank.

    ``machine`` is the tree's compiled machine: the body carries a
    ``states`` table beside ``drivers`` and the ``machine`` object, and
    declares ``DOCUMENT_VERSION``. Given no machine, this refuses: see
    ``_refuse_an_uncompiled_machine``.

    ``controls`` is the table the machine's `published_controls` compiled,
    published beside ``instructions`` and ADDITIVELY: the key is absent
    when the table is empty, exactly as ``bindings`` is, which is what
    makes "every document that declares no control is unchanged in every
    byte" true by construction rather than by inspection. It carries no
    EXPRESSION, so it never enters ``bind_document`` and cannot change
    the ``bindings`` table, and it does not move the version -- a
    consumer that ignores it still drives the machine from the
    declarations the document already published and still renders the
    truth.

    ``layers`` is gathered HERE and not by a producer (OpenSpec change
    ``declare-a-parts-layers``): ``serialize_node`` leaves each node's
    declared ``Layer`` objects in its entry, and ``_publish_layers`` turns
    them into the keys the document carries and the table at the top, one
    ``{"key", "label"}`` per distinct layer in the order a depth-first
    walk of the published tree first meets it, placed after
    ``instructions`` and ``controls``. A node entry's ``layers`` are the
    keys its class declares, never the ones it inherits from the nodes
    above it, which a consumer derives down the tree as it derives
    ``color``. Two different ``Layer`` objects of one key in one tree are
    refused, so no document is published. Both keys are ABSENT where
    nothing is declared, so a model that declares no layer publishes the
    bytes it published before layers existed; they move no version, a
    consumer that ignores them drawing the whole machine.

    ``places`` is what ``part_places`` found, published after ``machine``
    and ADDITIVELY: the key is absent when no joint of the tree stands
    anywhere, and from a producer that gives none, the capture of one
    instant. It moves no version, a consumer that ignores it drawing the
    whole machine.

    ``app`` is the record of the model's own app (OpenSpec change
    ``declare-a-models-app``): ``{'script', 'stylesheet'?}`` naming the
    files bundled beside the document, or ``{'refusal'}``. It is the
    body's LAST key, and absent when None, so a document whose root
    declares no app is unchanged in every byte; it does not move the
    version.
    """
    _refuse_an_uncompiled_machine(node, machine)
    layers = _publish_layers(root)
    if program is not None:
        raise TypeError(
            f'document_body was given a program ({program!r}): no machine '
            f'compiles one, and no document publishes one.')
    block = machine_block(machine, initial)
    states = states_table(machine.states)
    identifiers = set(drivers) | set(states) | machine.published_names()
    bindings = bind_document(root, sorted(identifiers), block, places)
    body = {
        'format': DOCUMENT_FORMAT,
        'version': DOCUMENT_VERSION,
        'drivers': drivers,
        'states': states,
        'instructions': instructions,
    }
    if controls:
        body['controls'] = controls
    if layers:
        body['layers'] = layers
    if bindings:
        body['bindings'] = bindings
    body['machine'] = block
    if places:
        body['places'] = places
    if app is not None:
        body['app'] = app
    return body


def layer_table(root):
    """The document's ``layers`` table of a serialized tree whose entries
    still hold their declared ``Layer`` objects, read without changing the
    tree: ``[]`` when no node declares one.

    The walk is depth-first in child order, so the table lists the layers
    in the order a reader of the tree first meets them, each node's own in
    declaration order. A key two different ``Layer`` objects share is
    refused, naming both and the root-relative path of the first node that
    declares each: the page looks a layer up by its key, and two labels of
    one key would make its buttons depend on which part was met first.
    """
    table = []
    first = {}

    def visit(entry, prefix):
        path = f"{prefix}{entry['name']}"
        for layer in entry.get('layers') or ():
            seen = first.get(layer.key)
            if seen is None:
                first[layer.key] = (layer, path)
                table.append({'key': layer.key, 'label': layer.label})
            elif seen[0] is not layer:
                raise ValueError(
                    f'two different layers share the key '
                    f'{layer.key!r}: {seen[0]!r} on {seen[1]} and '
                    f'{layer!r} on {path}; define a layer once and '
                    f'import it where it is declared')
        for child in entry.get('children', ()):
            visit(child, f'{path}/')

    visit(root, '')
    return table


def _publish_layers(root):
    """Replace each node entry's declared ``Layer`` objects by their keys,
    in place, and answer the document's ``layers`` table (``[]`` when no
    node declares one); see ``layer_table`` for the table and its
    refusal."""
    table = layer_table(root)

    def visit(entry):
        declared = entry.get('layers')
        if declared is not None:
            entry['layers'] = [layer.key for layer in declared]
        for child in entry.get('children', ()):
            visit(child)

    visit(root)
    return table


def _tree_path(node):
    """The root-relative path of a node, its ancestors' names joined by
    ``/``, as far as the node has been linked to its parent."""
    names = []
    current = node
    while current is not None:
        names.append(current.name)
        current = current._parent
    return '/'.join(reversed(names))


def compiled_controls(program, initial, machine=None):
    """The document's ``controls`` table, measured on the chains of the
    machine's coordinates. ``program`` is always ``None``, no machine
    compiling one.

    Called by the producers that publish the model's OWN declarations --
    the build's ``viewer.json`` and the export's ``manifest.json``. The
    headless browser-snapshot capture calls neither this nor
    ``instructions_table``: it BAKES one instant, its tree holds numbers
    rather than expressions, and a button naming an instruction that
    document does not list would be an inconsistent document.
    """
    if machine is not None:
        return machine.published_controls(initial)
    return {}


def marking_entries(node, marking_path):
    """One entry per marking a rigid node declares, in declaration order.

    No placement: the artifact already holds the artwork's surface in
    the part's own frame, so a consumer applies the part's operations to
    it exactly as it applies them to the part's model, and no consumer
    reproduces the placement arithmetic. No ``piece`` either: a piece is
    one thing to print, and a decal is a surface the maker applies.

    The ``mtime`` is the MARKING's -- the maximum over its own tracked
    set, the artwork included -- so a consumer that reloads on change
    sees a redrawn decal without the part appearing to change.
    """
    # Read directly: `declared_markings` is a member of the set every
    # node declares (the `leaf-contract` capability), and a node double of
    # the suite declares it too (`tests/stand_in.py`). A part that declares
    # no marking publishes nothing here.
    declared = node.declared_markings
    entries = []
    for name, marking in declared().items():
        artifact = node.marking_file(name)
        entries.append({
            'name': name,
            'model': marking_path(node, artifact),
            'color': marking.color,
            'mtime': node.marking_mtime(marking),
        })
    return entries


def _serialize_color(node, graph_values):
    """The node's own look under its `color` key (OpenSpec change
    `make-a-part-of-a-material`, design Decision 8): None; a `#rrggbb`
    string for a plain colour, a colour string as written; the look object
    `{base_color, metallic, roughness, transmission_weight}`; or
    `{when, on, off}` for a look chosen by state, either side one of the
    two, the condition as the two-colour choice publishes it."""
    from machinome.node.base import _node_look

    look = _node_look(node)
    if look is None:
        return None
    from machinome.material import _published
    return _published(look, graph_values)


def serialize_node(node, model_path, piece_id=None, *, graph_values=False,
                   marking_path=None, skin_path=None):
    """Serialize one node using ``model_path`` for rigid artifacts.

    The established parent-linking rule must run before recursion because a
    render may create and bind a fresh child on each invocation.  A rigid node
    is a terminal model reference; a flexible leaf is a terminal ``flexible``
    object carrying the spec its geometry travels as; a non-list/tuple
    non-rigid render keeps the existing partial-node representation for
    lifecycle validation to handle.

    ``piece_id``, when supplied, is called as ``piece_id(node, model)`` for
    every rigid node -- ``model`` being the reference just resolved above --
    and its return value is published as ``piece``. It defaults to ``None``
    so every existing caller keeps its previous, piece-free document.

    ``marking_path`` is resolved the same way: called as
    ``marking_path(node, artifact)`` for each marking a rigid node
    declares, it returns the reference published as that marking's
    ``model``. The ``markings`` list is ADDITIVE and absent on a node
    that declares none, so a consumer that ignores it renders exactly
    the picture it renders today -- and a caller that resolves no
    marking publishes the document it published before markings
    existed.

    ``skin_path`` is resolved the same way, as ``skin_path(node,
    artifact)`` for the file a part of a figure keeps
    (`machinome.node.figure`): what it returns is the ``model`` of the
    part's ``skin``, which stands in place of a model and a piece. A
    figure is an assembly's entry with its ``bones``. Without
    ``skin_path`` no file is opened: a part names none, and a figure's
    bones are those its class declares, with their turns and no heads.
    """
    data = {
        'name': node.name,
        'type': node._type,
        'color': _serialize_color(node, graph_values),
        'mtime': node.mtime,
        'operations': [operation._graph_serialized()
                       if graph_values and hasattr(operation, '_graph_serialized')
                       else operation.serialized for operation in node.operations],
    }
    if 'layers' in vars(node):
        raise TypeError(
            f'{_tree_path(node)} ({type(node).__name__}) assigns layers on '
            f"the instance; a node's layers are declared in its class body")
    declared = type(node)._declared_layers
    if declared:
        # The objects themselves: `document_body` replaces them by their
        # keys, once for every producer.
        data['layers'] = declared
    if node.rigid:
        model = model_path(node)
        data['model'] = model
        if piece_id is not None:
            data['piece'] = piece_id(node, model)
        if marking_path is not None:
            markings = marking_entries(node, marking_path)
            if markings:
                data['markings'] = markings
        return data

    if node.flexible:
        # No model reference and no piece: its geometry is the spec, and
        # a part that deforms is no printed solid.  The recursion stops
        # here for the same reason it stops at a rigid node -- a leaf.
        data['flexible'] = node.flexible_document(graph=graph_values)
        return data

    if bends(node):
        # No model reference and no piece: the figure above it says how
        # the mesh its file holds is bent.
        if skin_path is not None:
            data['skin'] = {'model': skin_path(node, skin_file(node)),
                            'mtime': skin_mtime(node)}
        return data

    children = node.render()
    if type(children) not in (list, tuple):
        return data

    node._link_children(children)
    if isinstance(node, Figure):
        data['bones'] = bones_document(node, graph=graph_values,
                                       heads=skin_path is not None)
    data['children'] = [
        serialize_node(child, model_path, piece_id,
                       graph_values=graph_values,
                       marking_path=marking_path, skin_path=skin_path)
        for child in children
    ]
    return data
