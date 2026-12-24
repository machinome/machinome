# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The cut of a one-layer export (OpenSpec change ``export-one-layer``).

Functions over dictionaries alone, importing nothing of the CAD layer: the
tree a producer serialized, whose entries still hold their declared
``Layer`` objects, is cut to the parts on one layer, and the controls of a
running document are rewritten to the cut tree's paths.

A **part** is an entry carrying ``model``, ``flexible`` or ``skin``; a
**group** is any other entry carrying ``children``, a figure with its
``bones`` among them; an entry with neither is dropped. A
part is kept when the layer's key is among its own entry's layers or among
those of an entry above it. The tree rule, bottom-up and in child order:

1. a part off the layer goes;
2. a group left with no child goes;
3. a group whose only remaining child is a group is joined to it, repeatedly:
   the joined entry is named ``A · B``, carries B's operations then A's (the
   viewer applies a list in order, so every part below keeps the world
   matrix it had), takes B's colour unless it is unset, the larger
   ``mtime``, B's ``type``, A's layers then B's that A does not name, B's
   ``bones`` when it is a figure, and B's children. A figure holds parts
   alone, so it is never the outer group of a join. A group a kept control names as its joint is never the outer
   group of a join, so no ``operation_span`` changes;
4. the root is always kept, joins an only-child group by the same rule, and
   is named by the layer's label.

Paths are root-relative tuples of names, the root's own being ``()``.
"""

#: What joins the names of two groups made one.
JOINED = ' · '


def _keys(entry):
    """The layer keys an entry names itself, whether it holds ``Layer``
    objects or keys."""
    return [getattr(layer, 'key', layer) for layer in entry.get('layers') or ()]


def _is_part(entry):
    return 'model' in entry or 'flexible' in entry or 'skin' in entry


def kept_parts(root, key):
    """The paths of the parts of ``root`` on the layer ``key``: its own
    entry names the key, or an entry above it does."""
    kept = set()

    def visit(entry, path, above):
        on = above or key in _keys(entry)
        if _is_part(entry):
            if on:
                kept.add(path)
            return
        for child in entry.get('children', ()):
            visit(child, path + (child['name'],), on)

    visit(root, (), False)
    return kept


def joint_groups(root, key, controls):
    """The paths of the groups a kept control of ``controls`` names as its
    joint. A control is kept when its part is a kept part or holds one."""
    kept = kept_parts(root, key)
    joints = set()
    for entry in controls.values():
        part = tuple(entry['part'])
        if part in kept or any(path[:len(part)] == part for path in kept):
            joints.add(tuple(entry['joint']))
    return joints


class _Cut:
    """One entry of the cut tree and the whole-tree paths it stands for: a
    part (``entry``), or a group (``fields``, the group's own keys without
    ``children``, and its cut ``kids``)."""

    def __init__(self, chain, entry=None, fields=None, kids=None):
        self.chain = chain
        self.entry = entry
        self.fields = fields
        self.kids = kids

    @property
    def is_group(self):
        return self.entry is None

    @property
    def name(self):
        return (self.entry or self.fields)['name']


def _joined(outer, inner):
    """``outer`` joined to ``inner``, its only child group."""
    a, b = outer.fields, inner.fields
    fields = {
        'name': f"{a['name']}{JOINED}{b['name']}",
        'type': b['type'],
        'color': b['color'] if b['color'] is not None else a['color'],
        'mtime': max((m for m in (a.get('mtime'), b.get('mtime'))
                      if m is not None), default=b.get('mtime')),
        'operations': list(b['operations']) + list(a['operations']),
    }
    named = _keys(a)
    layers = list(a.get('layers') or ())
    for layer in b.get('layers') or ():
        if getattr(layer, 'key', layer) not in named:
            layers.append(layer)
            named.append(getattr(layer, 'key', layer))
    if layers:
        fields['layers'] = layers
    if 'bones' in b:
        fields['bones'] = b['bones']
    return _Cut(outer.chain + inner.chain, fields=fields, kids=inner.kids)


def _cut(entry, path, key, joints, above):
    on = above or key in _keys(entry)
    if _is_part(entry):
        return _Cut([path], entry=entry) if on else None
    if 'children' not in entry:
        return None
    kids = [kid for kid in (
        _cut(child, path + (child['name'],), key, joints, on)
        for child in entry['children']) if kid is not None]
    if not kids:
        return None
    group = _Cut([path], fields={name: value for name, value in entry.items()
                                 if name != 'children'}, kids=kids)
    if len(kids) == 1 and kids[0].is_group and path not in joints:
        return _joined(group, kids[0])
    return group


def _built(cut, at, paths):
    for whole in cut.chain:
        paths[whole] = at
    if not cut.is_group:
        return cut.entry
    entry = dict(cut.fields)
    entry['children'] = [_built(kid, at + (kid.name,), paths)
                         for kid in cut.kids]
    return entry


def cut_tree(root, key, label, joints=()):
    """The tree of ``root`` cut to the layer ``key``, its root named
    ``label``, and the path map: each whole-tree path that stands in the cut
    tree, answered its cut path (a node joined into another answers the
    joined entry's). ``joints`` are the groups never joined to the group
    below them. The parts and the entries left alone are the very objects of
    ``root``; every joined entry and the new root are new."""
    joints = set(joints)
    cut = _cut(root, (), key, joints, False)
    if cut is None:
        cut = _Cut([()], fields={name: value for name, value in root.items()
                                 if name != 'children'}, kids=[])
    if cut.is_group:
        cut.fields = dict(cut.fields, name=label)
    else:
        # A model whose root is itself a part on the layer.
        cut.entry = dict(cut.entry, name=label)
    paths = {}
    return _built(cut, (), paths), paths


def rewrite_controls(controls, paths):
    """``controls`` for the cut tree: an entry whose part is not kept is
    left out, and the others' ``part`` and ``joint`` become their cut paths.
    Nothing else changes: a joint is never joined to the group below it, so
    its operations keep their indices and every ``operation_span`` is still
    the joint's placement."""
    rewritten = {}
    for name, entry in controls.items():
        part = tuple(entry['part'])
        if part not in paths:
            continue
        found = dict(entry)
        found['part'] = list(paths[part])
        found['joint'] = list(paths[tuple(entry['joint'])])
        rewritten[name] = found
    return rewritten
