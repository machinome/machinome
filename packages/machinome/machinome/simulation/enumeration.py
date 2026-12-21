# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The one authority on what drivers a machine has, and what they are
called from outside it.

`declared_drivers(cls)` answers for a single class. That was enough
while a machine declared its drivers on the root, and stops being
enough the moment a machine is built out of mechanisms: a printer's
drivers live on its axes, and the root may declare none at all. Every
flat namespace that has to name a driver -- the simulation bank, an
instruction target, the serialized document's driver table, the
loader's opening snapshot -- therefore reads THIS walk, keyed by
qualified id (`machinome.node.qualified`). One authority is the point:
the id in the document and the key in the bank are the same string
because they come from the same function, not because two
implementations agree.

The walk lives here, in the simulation layer, and freely imports the
node layer. The reverse never happens: `machinome/node/` owns the
qualification MECHANISM (it must, to deliver a qualified `set_state`
entry) and knows nothing about drivers beyond the declaration marker.
"""

from machinome.node.base import AbstractBaseNode
from machinome.node.qualified import (declared_drivers_of,
                                       declared_states_of, drive_tree)


#: Every state declared on ONE class, by class-local name -- the
#: single-class face, beside `driver.declared_drivers`. Re-exported here
#: so the two enumeration questions, "what does this class declare" and
#: "what does this tree declare", are answered from one module.
declared_states = declared_states_of


def qualified_drivers(root):
    """Every driver declared in `root`'s tree, by qualified id.

    Binding is not a side effect to apologize for: finding the children
    means rendering, and a state-consuming assembly cannot be rendered
    under no snapshot at all, so the walk binds each declaration's own
    default as it descends. The framework still invents nothing -- the
    declarations state the values, and a caller with a real snapshot
    (a simulation tick, a serialization pass) binds over them
    immediately.
    """
    return drive_tree(
        root, lambda node, path, name, declaration: declaration.default)


def qualified_states(root):
    """Every state declared in `root`'s tree, by qualified id.

    `qualified_drivers`'s twin, by the same rule and from the same walk
    machinery: the id in the clocked bank, the id a refusal names and
    the id a request is addressed by are the same string because they
    come from one function (OpenSpec change ``declare-the-state``).

    A tree that declares no state is walked exactly as `qualified_drivers`
    walks it and returns `{}`; a caller that wants BOTH tables without
    paying for two descents takes `qualified_declarations`, which
    returns the states beside the instructions and the controls.
    """
    found = {}
    drive_tree(
        root, lambda node, path, name, declaration: declaration.default,
        collected=found)
    return found


def qualified_declarations(root):
    """Every INSTRUCTION, every CONTROL and every STATE declared in
    `root`'s tree, from ONE walk: `(instructions, controls, states)`.

    Both are `{qualified_name: (node, path, declaration)}`, keyed by the
    declaring node's instance path joined with the declared name -- a
    root-declared one keeping its bare name, exactly as a root-declared
    driver does. That is what makes a `Button`'s instruction reference
    equal a key of the instructions table by CONSTRUCTION: the two names
    are qualified through the same path, by the same rule, in the same
    pass.

    One walk rather than two because `drive_tree`'s `visit` exists for
    exactly this -- "a caller that also needs something else declared
    per node pays for one walk rather than two" -- and `Sim.__init__`
    needs all three. `qualified_instructions`, `qualified_controls` and
    `qualified_states` are thin faces over it.

    The STATE table is `{qualified_id: declaration}`, the shape
    `qualified_drivers` returns, and it comes from the SAME pass rather
    than an additional one -- which is what makes a clocked discipline
    cost a stateless model nothing (OpenSpec change
    ``declare-the-state``, design section 16).
    """
    instructions = {}
    controls = {}
    states = {}

    def visit(node, path, _children):
        for name, instruction in getattr(node, 'instructions', {}).items():
            instructions['.'.join(path + (name,))] = (node, path, instruction)
        for name, control in getattr(node, 'controls', {}).items():
            controls['.'.join(path + (name,))] = (node, path, control)

    drive_tree(
        root, lambda node, path, name, declaration: declaration.default,
        visit, collected=states)
    return instructions, controls, states


def qualified_instructions(root):
    """Every instruction declared in `root`'s tree, by qualified name.

    `{qualified_name: (node, path, instruction)}`. An instruction is
    declared with class-local target names, so the declaring node's
    path is what turns `{'motor': 0.0}` into a target on
    `x_axis.motor`; a root-declared instruction keeps its bare name,
    exactly as a root-declared driver does.
    """
    return qualified_declarations(root)[0]


def qualified_controls(root):
    """Every control declared in `root`'s tree, by qualified name.

    `{qualified_name: (node, path, control)}`, the instruction table's
    twin and the other half of one walk.
    """
    return qualified_declarations(root)[1]


def bind_declared_defaults(root):
    """Bind every declared default across `root`'s tree, and return the
    enumeration.

    This is what the build/test loader calls so a driver-declaring
    project builds, tests and serves without binding its own defaults
    in `__init__`. A tree that declares no driver is left strictly
    alone -- not walked, not rendered -- so a driverless project loads
    exactly as it did before this existed. The structural pre-check
    below answers that question without rendering anything, which is
    the only way to answer it without already being the behaviour
    change it is guarding against.
    """
    if not tree_declares_drivers(root):
        return {}
    return drive_tree(
        root, lambda node, path, name, declaration: declaration.default)


def tree_declares_states(node, seen=None):
    """Whether anything in `node`'s constructed tree declares a `State`.

    `tree_declares_drivers`'s twin, structural and never rendering, and
    asked for one reason: a clocked simulation takes NO `dt`, and every
    other one must still be refused for omitting one, so the question
    has to be answered before anything is bound.

    A tree that declares no state is walked and nothing else happens:
    the clocked module is not imported, no clocked code path is entered,
    and the simulation constructed over it is the one that was
    constructed before this existed (OpenSpec change
    ``declare-the-state``).
    """
    if seen is None:
        seen = set()
    if id(node) in seen:
        return False
    seen.add(id(node))
    if declared_states_of(type(node)):
        return True
    for value in vars(node).values():
        if isinstance(value, AbstractBaseNode):
            candidates = (value,)
        elif isinstance(value, (list, tuple)):
            candidates = [item for item in value
                          if isinstance(item, AbstractBaseNode)]
        else:
            continue
        for child in candidates:
            if tree_declares_states(child, seen):
                return True
    return False


def tree_declares_drivers(node, seen=None):
    """Whether anything in `node`'s constructed tree declares a driver.

    Structural, never rendering: it walks the node instances a parent
    already holds -- on its own attributes, in its lists and tuples,
    and in whatever a previous pass linked as `children`. That is the
    same place `_attr_name_for` derives names from, so it sees the tree
    a linked walk would see, minus children a render has yet to create.
    A false negative there costs a driver-declaring project the loud
    unbound-state error it would have had anyway; a false positive
    costs one extra walk. Neither can silently change a driverless
    project, which is what this guard is for.
    """
    if seen is None:
        seen = set()
    if id(node) in seen:
        return False
    seen.add(id(node))
    if declared_drivers_of(type(node)) or declared_states_of(type(node)):
        # A STATE is a banked value the tree cannot render without, so a
        # tree that declares one is walked exactly as a driven one is
        # even where it declares no driver at all.
        return True
    for value in vars(node).values():
        if isinstance(value, AbstractBaseNode):
            candidates = (value,)
        elif isinstance(value, (list, tuple)):
            candidates = [item for item in value
                          if isinstance(item, AbstractBaseNode)]
        else:
            continue
        for child in candidates:
            if tree_declares_drivers(child, seen):
                return True
    return False
