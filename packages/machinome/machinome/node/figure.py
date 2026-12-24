# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""A figure: a body shown beside a machine, bent by the bones of a file.

What the core recognises by type, whatever node type reads the file:
`Figure`, the assembly whose parts bend, and `FigureBone`, the declaration of
a bone. A node package derives the two a project imports, and says in one
call, `holds`, which parts its figures take. Nothing here is imported by a
project.

A figure's parts hang on one skeleton of one file. Each part is kept as a
`.skin` file: its mesh at rest, in the figure's frame, with the bones and the
weights that move each vertex and the direction each corner of a triangle is
lit by. The file is of one object of one source, never of a node, so every
figure over that object shares it. The posed mesh is computed from it: with
`h` a bone's head at rest and `R` its turns composed as a part's operations
are, the first innermost,

    G(bone) = G(the bone it is attached to) . T(h) . R . T(-h)

and a vertex stands at the mean of `G(bone) . v` by its weights. The browser
viewer reads the same file and the bones and turns the document carries
(`bones_document`), and computes the same.
"""

import hashlib
import json
import os
import struct
from dataclasses import dataclass, field

import numpy as np

from machinome.expression_graph import depends_on_time

from . import phase as _phase
from .assembly import AssemblyNode, _rest_children
from .base import (AbstractBaseNode, _HASH_LEN, _atomic_write_bytes,
                   _compose_world_matrix, _mesh_library, _place_operation,
                   _seconds)
from .declarative import StructureError, declared_child_nodes
from .presentation import Union

#: The first bytes of a `.skin` file and the number of its layout.
_MARK = b'MSKN'
_FORMAT = 1

#: What a `.skin` file is made by, in its currency record: changed when the
#: same source would give another file.
_RECIPE = 'machinome.node.figure: a mesh at rest, its bones and normals, 1'

#: How many bones move one vertex.
_INFLUENCES = 4

#: The part class each figure class takes, and how a part of it says which
#: object of its source it is.
_parts = {}

#: The `.skin` files read, for the rest of the process, by path: the
#: observation the file was read under and the `Skin`.
_skins = {}


def holds(figure_class, part_class, declared_object):
    """Say that a `figure_class` holds parts of `part_class`;
    `declared_object(part)` is the object of its source a part declares, a
    string or None, which names the part's `.skin` file with the source."""
    _parts[figure_class] = (part_class, declared_object)


def _held(figure):
    for klass in type(figure).__mro__:
        if klass in _parts:
            return _parts[klass]
    raise TypeError(f'{type(figure).__name__} is a figure of no part class')


##############################################
# Bones

class FigureBone:
    """The declaration of a bone, by its name in the file, in the body of a
    figure class, under any attribute.

    Read on an instance the attribute is that figure's own bone; read on the
    class, this declaration. Nothing is judged here: the class statement
    does (`collect_bones`), which can name the class and the attribute.
    """

    _owner = None

    def __init__(self, name):
        self._name = name

    def __set_name__(self, owner, attribute):
        # The first placement is the declaration. Nothing is raised: Python
        # 3.11 wraps what __set_name__ raises in a RuntimeError.
        if self._owner is None:
            self._owner = owner

    def __get__(self, figure, owner=None):
        if not isinstance(figure, Figure):
            return self
        if self._owner is None:
            raise _outside_a_body(
                f'{type(figure).__name__}.{_attribute_of(type(figure), self)}',
                self)
        bones = figure.__dict__.setdefault('_bones', {})
        if self._name not in bones:
            bones[self._name] = _OwnBone(figure, self._name)
        return bones[self._name]

    def __repr__(self):
        return f'{type(self).__name__}({self._name!r})'


def _attribute_of(cls, declaration):
    return next(attribute for klass in cls.__mro__
                for attribute, value in vars(klass).items()
                if value is declaration)


def _outside_a_body(place, declaration):
    return TypeError(
        f'{place} = {declaration!r} was assigned outside a class body: a '
        f'Bone is declared in the body of the FigureNode it belongs to')


def collect_bones(cls, name):
    """Judge the bones the class statement of `cls`, a class named `name`,
    sees, and keep them on a figure class as `_declared_bones`: each bone's
    name by its attribute.

    The walk is the one an `App` is found by: each attribute of each class of
    the method resolution order, a plain mixin's included, counted once at
    the first class holding it, so a subclass assigning to a base's attribute
    replaces its bone. Every refusal is a `TypeError` naming the class and
    the attribute.
    """
    seen, found = set(), {}
    for klass in cls.__mro__:
        for attribute, value in vars(klass).items():
            if attribute in seen:
                continue
            seen.add(attribute)
            if isinstance(value, FigureBone):
                found[attribute] = (klass, value)
    figure = hasattr(cls, '_declared_bones')
    declared = {}
    for attribute, (klass, bone) in found.items():
        place = f'{klass.__name__}.{attribute}'
        if not figure:
            seen_by = '' if klass is cls else f' (inherited by {name})'
            raise TypeError(
                f'{place} = {bone!r}{seen_by}: a Bone belongs in a '
                f'FigureNode, and {name} is not one')
        if bone._owner is None:
            raise _outside_a_body(place, bone)
        if not isinstance(bone._name, str) or not bone._name:
            raise TypeError(
                f'{place} = {bone!r} names no bone: a Bone takes the '
                f"bone's name in Blender, a non-empty string")
        other = declared.get(bone._name)
        if other is not None:
            raise TypeError(
                f'{name} declares the bone {bone._name!r} twice, as '
                f'{attribute!r} and as {other!r}: a bone has one attribute')
        declared[bone._name] = attribute
    if figure:
        cls._declared_bones = {attribute: bone
                               for bone, attribute in declared.items()}


class _OwnBone:
    """One figure's own bone: what `self.<attribute>` is in it.

    `operations` holds its turns, as a node's holds its placements, so the
    sweep before the figure's next `simulate()` drops them by the same rule.
    """

    def __init__(self, figure, name):
        self._figure = figure
        self._name = name
        self.operations = []

    def __repr__(self):
        return f'Bone({self._name!r}) of {self._figure.name}'

    def rotate(self, angle, axis):
        """Turn the bone by `angle` degrees about `axis`, a direction in the
        figure's frame at rest, through the bone's head, and return it."""
        figure = self._figure
        phase = _phase.current()
        if (phase is None or phase.kind != _phase.SIMULATE
                or phase.assembly is not figure):
            raise RuntimeError(
                f'the bone {self._name!r} of {_called(figure)} was turned '
                f"{_where(phase, figure)}: a figure's bones are turned in its "
                f'own simulate(). Give {type(figure).__name__} a port, set '
                f'the port from the machine, and turn the bone by it in '
                f'{type(figure).__name__}.simulate().')
        from .operations import Rotation  # brings the mesh library in
        _place_operation(self, Rotation(angle, axis, figure))
        return self

    @property
    def mesh(self):
        """The piece of the posed body the bone carries, closed, in world
        coordinates, as a fresh mesh the caller may change."""
        return _carried(self._figure, self._name)


def _called(node):
    """A node by its class and its name in the tree, for a message."""
    cls = type(node).__name__
    return cls if node.name == cls else f'{cls} {node.name!r}'


def _where(phase, figure):
    if phase is None:
        return 'outside a simulation'
    if phase.assembly is figure:
        return f'in its {phase.kind}()'
    return f'in {phase.kind}() of {_called(phase.assembly)}'


##############################################
# The figure

class Figure(AssemblyNode):
    """An assembly whose parts bend by the bones of one skeleton, and which
    is no part of the machine: neither it nor its parts are rigid, so no
    piece, no owner and no check over printed solids comes to them.

    A declared part is this figure's from its construction, so what is asked
    of it first is never answered as of a rigid part. The parts are judged
    when they are linked (`_adopt`).

    What this module keeps on an instance begins with an underscore:
    `_bones`, its own bones by name; `_present`, its parts as last linked;
    `_posed`, its parts' vertices as last bent.
    """

    #: The bones of the class, their names by attribute (`collect_bones`).
    _declared_bones = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        part_class, _ = _held(self)
        for child in declared_child_nodes(self):
            if isinstance(child, part_class):
                child._parent = self
                child.rigid = False

    def _link_children(self, children):
        super()._link_children(children)
        for child in children:
            _adopt(self, child)
        self._present = tuple(children)


def _adopt(figure, child):
    """Take `child` as a part of `figure`: refused unless it is of the part
    class the figure holds, on the file of the parts before it, with nothing
    that needs a rigid surface; then not rigid any more, this instance
    alone."""
    part_class, _ = _held(figure)
    if not isinstance(child, part_class):
        raise TypeError(
            f'{_called(figure)} holds {child.name!r}, which is a '
            f'{type(child).__name__}: a figure holds {part_class.__name__} '
            f'parts only. Put it beside the figure, in the assembly that '
            f'holds the figure.')
    for marking in child.declared_markings():
        raise TypeError(
            f'{_called(figure)} holds {child.name!r}, and '
            f'{type(child).__name__} declares the marking {marking!r}: a '
            f"marking lies on a rigid part's surface, and a figure's part "
            f'bends')
    if getattr(child, 'adjust', None) is not None:
        raise TypeError(
            f'{_called(figure)} holds {child.name!r}, and '
            f'{type(child).__name__} has an adjust(): a hook may change the '
            f"vertices the file's weights belong to. Correct the object in "
            f'its file.')
    first = figure.__dict__.setdefault('_first_part', child)
    if first.src != child.src:
        raise TypeError(
            f'{_called(figure)} holds parts of two files: {first.name!r} is '
            f'read from {first.src} and {child.name!r} from {child.src}. The '
            f'parts of a figure are objects of one file, on one armature.')
    if child.rigid:
        child.rigid = False


def _present_parts(figure):
    """The parts the figure has in the machine, linked and placed at rest:
    its render() runs here when nothing has run it."""
    present = figure.__dict__.get('_present')
    return _rest_children(figure) if present is None else present


def _rendering(figure):
    """Whether the figure's own render() is running."""
    return figure.__dict__.get('_rendering', False)


##############################################
# The file of one object

@dataclass(eq=False)
class Skin:
    """What a `.skin` file holds. `header` is its header; each array is the
    file's own, little-endian: `vertices` at rest, the `bones` that move each
    and their `weights`, the vertex each drawn corner stands on (`corners`)
    and its `normals`, and `triangles` over the corners."""

    header: dict
    vertices: np.ndarray
    bones: np.ndarray
    weights: np.ndarray
    corners: np.ndarray
    normals: np.ndarray
    triangles: np.ndarray
    _owners: np.ndarray = field(default=None, repr=False)
    _pieces: dict = field(default_factory=dict, repr=False)

    @property
    def faces(self):
        """The triangles over the vertices, which a sharp edge does not
        open."""
        return self.corners[self.triangles].astype(np.int64)

    def content(self):
        """The bytes of the file."""
        header = json.dumps(self.header, ensure_ascii=False,
                            separators=(',', ':')).encode('utf-8')
        header += b' ' * (-len(header) % 4)
        return b''.join((
            _MARK, struct.pack('<II', _FORMAT, len(header)), header,
            *(getattr(self, name).astype(kind).tobytes()
              for name, _, kind, _ in _ARRAYS)))

    def owners(self):
        """The bone that carries each triangle, by its place in the header:
        the one whose weights over the three vertices sum to the most, the
        first of equal ones."""
        if self._owners is None:
            faces = self.faces
            shares = np.zeros((len(faces), len(self.header['bones'])))
            row = np.arange(len(faces))
            for corner in range(3):
                for k in range(_INFLUENCES):
                    np.add.at(shares, (row, self.bones[faces[:, corner], k]),
                              self.weights[faces[:, corner], k])
            # Weights are kept in single precision, so equal sums differ in
            # their last digits.
            self._owners = np.round(shares, 5).argmax(axis=1)
        return self._owners

    def piece(self, bone):
        """The piece `bone` carries: (the vertices it uses, its triangles
        over those and one more vertex for each rim, the rims as places
        among those vertices, whether it closes); or None for no triangle.
        """
        if bone not in self._pieces:
            self._pieces[bone] = _piece(self.faces[self.owners() == bone])
        return self._pieces[bone]


#: The arrays of a `.skin` file in order: the field, the count of the header
#: that says how many rows, the kind of number, and how many a row has.
_ARRAYS = (('vertices', 'vertices', '<f4', 3),
           ('bones', 'vertices', '<u2', _INFLUENCES),
           ('weights', 'vertices', '<f4', _INFLUENCES),
           ('corners', 'corners', '<u4', None),
           ('normals', 'corners', '<f4', 3),
           ('triangles', 'triangles', '<u4', 3))


def make_skin(name, armature, bones, vertices, influences, faces, normals):
    """The `Skin` of the object `name`, at rest in the figure's frame.

    `bones` is `(name, head, the name of the bone it is attached to or
    None)` in any order; `influences` three arrays, the vertex, the place of
    the bone in `bones` and the weight of each share a bone has in a vertex,
    every vertex having one at least; `faces` the triangles over `vertices`
    and `normals` the direction of each of their corners.

    A vertex keeps its four largest weights, made to sum to one. Two vertices
    that stand in one place and move as one are one vertex, as the rigid part
    of the same object welds them.
    """
    order = _attached_first(bones)
    place = np.empty(len(bones), dtype=np.int64)
    place[order] = np.arange(len(bones))

    vertices = np.asarray(vertices, dtype='<f8') + 0.0
    owned, shared = _largest(len(vertices), influences, place)
    vertices, owned, shared, faces = _welded(vertices, owned, shared,
                                             np.asarray(faces))
    vertices = vertices.astype('<f4')

    # One drawn corner for each pair of a vertex and a direction.
    normals = np.asarray(normals, dtype=np.float64).reshape(-1, 3)
    lengths = np.linalg.norm(normals, axis=1)[:, None]
    normals = (normals / np.where(lengths > 0, lengths, 1)).astype('<f4') + 0.0
    drawn = np.empty(len(normals), dtype=[('vertex', '<u4'),
                                          ('normal', '<f4', 3)])
    drawn['vertex'], drawn['normal'] = faces.reshape(-1), normals
    corners, triangles = _distinct(drawn)

    listed, places = [], {}
    for k in order:
        bone, head, parent = bones[k]
        entry = {'name': bone, 'head': [float(value) for value in head]}
        if parent is not None:
            entry['parent'] = places[parent]
        places[bone] = len(listed)
        listed.append(entry)
    return Skin(
        {'object': name, 'armature': armature, 'bones': listed,
         'open_edges': _unpaired_edges(faces), 'vertices': len(vertices),
         'corners': len(corners), 'triangles': len(faces)},
        vertices, owned, shared, corners['vertex'], corners['normal'],
        triangles.reshape(-1, 3))


def _attached_first(bones):
    """The places of `bones` with every bone after the one it is attached
    to, and otherwise as they are."""
    places = {name: k for k, (name, _, _) in enumerate(bones)}
    ordered, taken = [], set()

    def take(k):
        if k in taken:
            return
        taken.add(k)
        if bones[k][2] is not None:
            take(places[bones[k][2]])
        ordered.append(k)

    for k in range(len(bones)):
        take(k)
    return ordered


def _largest(count, influences, place):
    """The bones and the weights of `count` vertices, four a vertex, the
    largest first, a tie by the bones' order; an unused place holds 0."""
    vertex, bone, weight = influences
    bone = place[np.asarray(bone, dtype=np.int64)]
    vertex = np.asarray(vertex, dtype=np.int64)
    weight = np.asarray(weight, dtype=np.float64)
    order = np.lexsort((bone, -weight, vertex))
    vertex, bone, weight = vertex[order], bone[order], weight[order]
    rank = np.arange(len(vertex)) - np.searchsorted(vertex, vertex)
    kept = rank < _INFLUENCES
    owned = np.zeros((count, _INFLUENCES), dtype='<u2')
    shared = np.zeros((count, _INFLUENCES))
    owned[vertex[kept], rank[kept]] = bone[kept]
    shared[vertex[kept], rank[kept]] = weight[kept]
    shared /= shared.sum(axis=1)[:, None]
    return owned, shared.astype('<f4')


def _distinct(rows):
    """The distinct rows of an array of records in the order they are first
    met, and the place of each row among them."""
    _, first, inverse = np.unique(
        rows.view(np.dtype((np.void, rows.dtype.itemsize))).reshape(-1),
        return_index=True, return_inverse=True)
    order = np.argsort(first)
    place = np.empty_like(order)
    place[order] = np.arange(len(order))
    return rows[first[order]], place[inverse.reshape(-1)]


def _welded(vertices, owned, shared, faces):
    rows = np.empty(len(vertices), dtype=[
        ('vertex', '<f8', 3), ('bones', '<u2', _INFLUENCES),
        ('weights', '<f4', _INFLUENCES)])
    rows['vertex'], rows['bones'], rows['weights'] = vertices, owned, shared
    rows, place = _distinct(rows)
    return rows['vertex'], rows['bones'], rows['weights'], place[faces]


def _unpaired_edges(faces):
    """How many edges do not join two triangles: none in a closed mesh."""
    edges = np.sort(np.vstack([faces[:, pair] for pair in
                               ((0, 1), (1, 2), (2, 0))]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return int((counts != 2).sum())


class _SkinSource:
    """The currency of a part's `.skin` file, asked and recorded by the node
    base's own rule over the source file alone: no class, no module and no
    class recipe is in it, so no part but one of another object, and no edit
    but one of the file, makes it stale."""

    source_recipe = None

    _up_to_date = AbstractBaseNode._up_to_date
    _content_verified = AbstractBaseNode._content_verified
    _tracked_mtime_ns = AbstractBaseNode._tracked_mtime_ns
    _tracked_digest = AbstractBaseNode._tracked_digest
    _tracked_previous_digest = AbstractBaseNode._tracked_previous_digest
    _tracked_fingerprint = AbstractBaseNode._tracked_fingerprint
    _previous_rule_carries = AbstractBaseNode._previous_rule_carries
    _declared_recipe = AbstractBaseNode._declared_recipe
    _own_whole_files = AbstractBaseNode._own_whole_files
    _effective_whole_files = AbstractBaseNode._effective_whole_files

    def __init__(self, part):
        self.files = {part.src}
        self.scope = {}
        self.whole_files = set()
        self._project_root = part._project_root
        self.path = skin_file(part)

    def _artifact_recipe(self, path):
        return _RECIPE

    def current(self):
        return self._up_to_date(self.path)

    def write(self, skin):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        _atomic_write_bytes(
            self.path, skin.content(), self._tracked_mtime_ns(self.files),
            self._tracked_digest(self.files),
            self._tracked_fingerprint(self.files), _RECIPE)


def bends(node):
    """Whether `node` is a part of a figure, linked under it."""
    return isinstance(getattr(node, '_parent', None), Figure)


def skin_file(part):
    """Where the geometry of a figure's part is kept: named for its source
    and the object it declares, so parts over one object share it."""
    _, declared_object = _held(part._parent)
    stem = os.path.splitext(os.path.basename(part.src))[0]
    digest = hashlib.sha256(
        json.dumps(declared_object(part)).encode()).hexdigest()[:_HASH_LEN]
    return os.path.join(part.build_dir, f'{stem}-{digest}.skin')


def skin_mtime(part):
    """The stamp the file carries, as the document records it."""
    source = _SkinSource(part)
    return _seconds(source._tracked_mtime_ns(source.files))


def skin_is_current(part):
    return _SkinSource(part).current()


def publish_skin(part, make, admit):
    """Make the `.skin` file of a figure's part current.

    `make()` gives the `Skin` of the part's source and is called only when
    the file is stale; `admit(header)` refuses what this part does not take,
    and is asked whether or not the file is stale, since another part may
    have made it. The figure's own rules are judged with it: the bones it
    declares, and one armature for its parts. Nothing is written when
    anything is refused.
    """
    source = _SkinSource(part)
    current = source.current()
    skin = read_skin(source.path) if current else make()
    admit(skin.header)
    figure = part._parent
    judged = figure.__dict__.setdefault('_judged', [])
    _agreed(figure, [*judged, (part, skin.header)])
    if not current:
        source.write(skin)
    judged.append((part, skin.header))


def read_skin(path):
    """The `Skin` at `path`, from this process's entry for the file as it
    is."""
    status = os.stat(path)
    observed = (status.st_size, status.st_ino, status.st_mtime_ns)
    entry = _skins.get(path)
    if entry is None or entry[0] != observed:
        with open(path, 'rb') as stream:
            content = stream.read()
        entry = _skins[path] = (observed, _decoded(path, content))
    return entry[1]


def _decoded(path, content):
    mark, version, length = struct.unpack_from('<4sII', content)
    if (mark, version) != (_MARK, _FORMAT):
        raise ValueError(f'{path} is not the geometry of a figure')
    header = json.loads(content[12:12 + length].decode('utf-8'))
    at, arrays = 12 + length, {}
    for name, count, kind, columns in _ARRAYS:
        size = header[count] * (columns or 1)
        array = np.frombuffer(content, kind, size, at)
        arrays[name] = array if columns is None else array.reshape(-1, columns)
        at += array.nbytes
    return Skin(header, **arrays)


##############################################
# What a figure's parts agree on

def _agreed(figure, headers):
    """The armature's bones, as the header lists them, that every `(part,
    header)` of `headers` hangs on; `[]` for no part. Refused when two parts
    hang on two armatures, or the figure declares a bone theirs does not
    have."""
    if not headers:
        return []
    first, header = headers[0]
    armature = header['armature']
    for part, other in headers[1:]:
        if other['armature'] != armature:
            raise ValueError(
                f'{_called(figure)} hangs on two armatures of {first.src}: '
                f'{first.name!r} on {armature!r} and {part.name!r} on '
                f"{other['armature']!r}. The parts of a figure hang on one: "
                f'attach both objects to it in Blender and save the file.')
    names = [bone['name'] for bone in header['bones']]
    for attribute, name in type(figure)._declared_bones.items():
        if name not in names:
            raise ValueError(
                f'{_called(figure)} declares {attribute} = Bone({name!r}), '
                f'and the armature {armature!r} of {first.src} has no bone '
                f'{name!r}. It has '
                + ', '.join(repr(known) for known in names) + '.')
    return header['bones']


def _hanging(figure):
    """The figure's present parts with their skins, and the bones they
    hang on."""
    parts = [(part, read_skin(skin_file(part)))
             for part in _present_parts(figure)]
    return parts, _agreed(figure, [(part, skin.header)
                                   for part, skin in parts])


##############################################
# The pose

def _turns(figure, name):
    bone = figure.__dict__.get('_bones', {}).get(name)
    return () if bone is None else bone.operations


def _motions(figure, bones):
    """Each bone's motion at the state the figure stands in, a 4x4 matrix in
    the figure's frame, in the order of `bones`."""
    motions = np.empty((len(bones), 4, 4))
    for k, bone in enumerate(bones):
        motion = np.eye(4)
        turns = _turns(figure, bone['name'])
        if turns:
            to_head, from_head = np.eye(4), np.eye(4)
            to_head[:3, 3], from_head[:3, 3] = bone['head'], bone['head']
            to_head[:3, 3] *= -1
            motion = to_head
            for turn in turns:
                motion = turn.matrix() @ motion
            motion = from_head @ motion
        if 'parent' in bone:
            motion = motions[bone['parent']] @ motion
        motions[k] = motion
    return motions


def _bent(skin, motions):
    """The vertices of `skin` as `motions` carry them, in double
    precision."""
    rest = skin.vertices.astype(np.float64)
    bent = np.zeros_like(rest)
    for k in range(_INFLUENCES):
        carried = motions[skin.bones[:, k]]
        moved = (np.einsum('vij,vj->vi', carried[:, :3, :3], rest)
                 + carried[:, :3, 3])
        bent += skin.weights[:, k, None].astype(np.float64) * moved
    return bent


def _posed_vertices(figure, path, skin, motions):
    """The vertices of `skin` at the state the figure stands in, bent once
    for that state and kept until a bone moves."""
    key = motions.tobytes()
    posed = figure.__dict__.setdefault('_posed', {})
    kept = posed.get(path)
    if kept is None or kept[0] is not skin or kept[1] != key:
        kept = posed[path] = (skin, key, _bent(skin, motions))
    return kept[2]


def posed_mesh(part):
    """A figure's part as the figure stands, in the figure's frame before
    the part's own operations: a fresh mesh. The operations its figure's
    render() gives it are there when this returns, but for a reading made in
    that render() itself."""
    figure = part._parent
    if not _rendering(figure):
        _present_parts(figure)
    path = skin_file(part)
    skin = read_skin(path)
    bones = _agreed(figure, [(part, skin.header)])
    vertices = _posed_vertices(figure, path, skin, _motions(figure, bones))
    return _mesh_library().Trimesh(vertices.copy(), skin.faces, process=False)


def present_posed(part):
    """The presentation of a figure's part: the import of its posed mesh,
    published beside its other artifacts under a name of its own for each
    pose, as a flexible part's is for each binding. A turn that follows
    animation time has no instant to picture, and gives no geometry."""
    figure = part._parent
    bones = _agreed(figure, [(part, read_skin(skin_file(part)).header)])
    if any(depends_on_time(turn.angle)
           for bone in bones for turn in _turns(figure, bone['name'])):
        return Union(())
    pose = hashlib.sha256(
        _motions(figure, bones).tobytes()).hexdigest()[:_HASH_LEN]
    part.publish_artifact(
        f'{part.basepath}-{pose}.stl',
        lambda temporary: posed_mesh(part).export(temporary, file_type='stl'))
    return part.artifact_import(
        f'{os.path.basename(part.basepath)}-{pose}.stl')


##############################################
# The piece a bone carries

def _rims(faces):
    """The rims of a piece of a surface, each a loop of vertices that names
    none twice, or None where an edge leads nowhere. A rim is followed along
    the triangles beside it."""
    edges = np.vstack([faces[:, pair] for pair in ((0, 1), (1, 2), (2, 0))])
    edges = [tuple(edge) for edge in edges.tolist()]
    present = set(edges)
    following = {}
    for start, end in edges:
        if (end, start) not in present:
            following.setdefault(start, []).append(end)
    rims = []
    while following:
        path = [next(iter(following))]
        at = {path[0]: 0}
        while path[-1] in following:
            ends = following[path[-1]]
            end = ends.pop()
            if not ends:
                del following[path[-1]]
            if end not in at:
                at[end] = len(path)
                path.append(end)
                continue
            # Back at a vertex of the path: what lies between is a rim of
            # its own, so rims that touch at a vertex stay apart.
            start = at[end]
            rims.append(path[start:])
            for vertex in path[start + 1:]:
                del at[vertex]
            del path[start + 1:]
        if len(path) > 1:
            return None
    return rims


def _piece(faces):
    if not len(faces):
        return None
    rims = _rims(faces)
    closes = rims is not None
    used, faces = np.unique(faces, return_inverse=True)
    faces = faces.reshape(-1, 3)
    rims = [np.searchsorted(used, rim) for rim in rims or ()]
    fans = [np.column_stack([np.roll(rim, -1), rim,
                             np.full(len(rim), len(used) + k)])
            for k, rim in enumerate(rims)]
    faces = np.vstack([faces, *fans])
    return used, faces, rims, closes and not _unpaired_edges(faces)


def _carried(figure, name):
    """The piece of the posed body the bone `name` of `figure` carries: of
    each present part the triangles whose weight is largest on it, each rim
    closed to its mean point, joined and carried to the world."""
    if _rendering(figure):
        raise StructureError(
            f'{_called(figure)}: the mesh of the bone {name!r} was asked in '
            f"the figure's own render(), which is still choosing and placing "
            f'the parts it is cut from. Ask the mesh of a part there, or the '
            f"bone's in simulate().")
    trimesh = _mesh_library()
    parts, bones = _hanging(figure)
    motions = _motions(figure, bones)
    index = [bone['name'] for bone in bones].index(name) if bones else None
    pieces = []
    for part, skin in parts:
        piece = skin.piece(index)
        if piece is None:
            continue
        used, faces, rims, closes = piece
        if not closes:
            raise ValueError(
                f'{_called(figure)}: what the bone {name!r} carries of '
                f'{part.name!r} does not close, because '
                f"{skin.header['object']!r} in {part.src} is not a closed "
                f'solid there.')
        vertices = _posed_vertices(figure, skin_file(part), skin,
                                   motions)[used]
        mesh = trimesh.Trimesh(
            np.vstack([vertices, *(vertices[rim].mean(axis=0)
                                   for rim in rims)]),
            faces, process=False)
        mesh.apply_transform(_compose_world_matrix(part))
        pieces.append(mesh)
    if not pieces:
        raise ValueError(
            f'{_called(figure)}: the bone {name!r} carries no triangle of '
            f'its parts, so it has no mesh: other bones move every vertex '
            f'there is more than it does.')
    return trimesh.util.concatenate(pieces)


##############################################
# The document

def bones_document(figure, graph=False, heads=True):
    """The `bones` of a figure's entry, in the order of its parts' files:
    each bone's name, head and parent, and the turns of one the figure turns,
    in the form of a part's operations. Without `heads` no file is opened,
    and the list is of the bones the class declares."""
    if heads:
        _, bones = _hanging(figure)
    else:
        bones = [{'name': name} for name in
                 type(figure)._declared_bones.values()]
    listed = []
    for bone in bones:
        entry = dict(bone)
        turns = _turns(figure, bone['name'])
        if turns:
            entry['turns'] = [turn._graph_serialized() if graph
                              else turn.serialized for turn in turns]
        listed.append(entry)
    return listed
