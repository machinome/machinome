# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The B-rep engine, on OCCT: every operation on a B-rep shape.

The provider of the core's B-rep engine contract, whose seam is
`machinome.engine.brep_engine`: the B-rep engine's role, a module of the
engine package, and the one address of the B-rep operations a project
calls directly:
`intersect_shapes`, `fuse_shapes`, `placed_shape`, `solid_count` and
`solid_volume`. Each operation is defined here once, under one name.

The currency is the kernel's own object: an `OCP.TopoDS.TopoDS_Shape`, or
one of its subtypes. The engine adds no type around it; every operation
that returns geometry returns one, and `as_shape` admits a CAD front end's
object by the `.wrapped` attribute CadQuery and build123d share.

Everything here is OCP and numpy: the engine imports no CAD front end, no
trimesh, and from the framework only the engine package, for the error
types it raises, and the extras module, for the refusal it raises before
importing OCP when the `brep` extra is not installed. It keeps no state;
caching is its caller's choice.
"""

from itertools import product
import math

from machinome.extras import require_extra

# The OCCT binding is the `brep` extra's: refused here, before it is
# imported, by the line that installs it. The seam
# (`machinome.engine.brep_engine`) reads this refusal as an absent engine.
require_extra('brep', 'the B-rep engine (machinome.engine.brep)', 'OCP')

import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepAlgoAPI import (BRepAlgoAPI_Common, BRepAlgoAPI_Fuse,
                             BRepAlgoAPI_Section)
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_Copy, BRepBuilderAPI_MakeVertex,
                                BRepBuilderAPI_Transform)
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepExtrema import BRepExtrema_DistShapeShape, BRepExtrema_SupportType
from OCP.Extrema import Extrema_ExtFlag_MIN
from OCP.BRepGProp import BRepGProp, BRepGProp_Face
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.GCPnts import GCPnts_AbscissaPoint
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec
from OCP.Precision import Precision
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import (TopAbs_EDGE, TopAbs_FACE, TopAbs_IN, TopAbs_OUT,
                        TopAbs_SOLID, TopAbs_UNKNOWN, TopAbs_VERTEX)
from OCP.TopExp import TopExp
from OCP.TopoDS import TopoDS, TopoDS_Builder, TopoDS_Compound, TopoDS_Shape

from machinome.engine import (BrepCommonInconsistency,
                              BrepCommonVerificationError)

# The kernel's moved spellings. OCP 8 moved the collection types to
# OCP.collections under their template names and dropped the `_s` of
# TopoDS's downcasts; OCP 7.8, the binding this package declares, has the
# older spellings. Each is named here, the declared spelling first, and
# nowhere else in this module.
try:
    from OCP.TopTools import (
        TopTools_IndexedDataMapOfShapeListOfShape as _EdgeFaceMap,
        TopTools_IndexedMapOfShape as _ShapeMap,
        TopTools_ListOfShape as _ShapeList)
except ImportError:
    from OCP.collections import (
        IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher
        as _EdgeFaceMap,
        IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as _ShapeMap,
        List_TopoDS_Shape as _ShapeList)
_to_solid, _to_face, _to_edge, _to_vertex = (
    getattr(TopoDS, f'{kind}_s', None) or getattr(TopoDS, kind)
    for kind in ('Solid', 'Face', 'Edge', 'Vertex'))
# A box's six limits: OCP 7.8's Bnd_Box.Get(), which OCP 8 cannot return to
# Python, else OCP 8's six getters, which OCP 7.8 lacks. Not the corners:
# OCP 7.8's CornerMax() reads the lower open flags for y and z.
if not hasattr(Bnd_Box, 'GetXMin'):
    _box_limits = Bnd_Box.Get
else:
    def _box_limits(box):
        return (box.GetXMin(), box.GetYMin(), box.GetZMin(),
                box.GetXMax(), box.GetYMax(), box.GetZMax())
# End of the kernel's moved spellings.

#: The B-rep engine contract version this engine implements.
CONTRACT = 2


########################################
# Currency


def as_shape(obj):
    """`obj` as the engine's currency: itself when it is a
    `TopoDS_Shape`, else the `TopoDS_Shape` it carries as `.wrapped`.

    A rewrap, never a translation: nothing is copied, healed or
    tessellated. Anything else is refused naming its type.
    """
    if isinstance(obj, TopoDS_Shape):
        return obj
    wrapped = getattr(obj, 'wrapped', None)
    if isinstance(wrapped, TopoDS_Shape):
        return wrapped
    kind = type(obj)
    raise TypeError(
        f'The OCCT B-rep engine takes an OCP.TopoDS.TopoDS_Shape, or an '
        f'object carrying one as .wrapped, not {kind.__module__}.'
        f'{kind.__qualname__}')


def compound(shapes):
    """One compound holding every shape given, in order."""
    result = TopoDS_Compound()
    builder = TopoDS_Builder()
    builder.MakeCompound(result)
    for shape in shapes:
        builder.Add(result, shape)
    return result


def read_brep(path):
    """The shape the BREP file at `path` holds."""
    shape = TopoDS_Shape()
    BRepTools.Read_s(shape, path, BRep_Builder())
    if shape.IsNull():
        raise ValueError(f'Could not import {path}')
    return shape


def write_brep(shape, path):
    """Write `shape`'s BREP to `path`.

    Writes whatever triangulation the shape carries alongside its
    topology, so a caller wanting the BREP independent of tessellation
    writes it before `write_stl` meshes the shape.
    """
    BRepTools.Write_s(shape, path)


def write_stl(shape, path, linear_deflection, angular_deflection):
    """Tessellate `shape` at the given deflections and write it to `path`
    as a binary STL, and nothing else.

    The deflection is relative to each edge's size and the mesher runs in
    parallel, as CadQuery's `exportStl` does; the triangulation is stored
    on the shape.
    """
    BRepMesh_IncrementalMesh(shape, linear_deflection, True,
                             angular_deflection, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, path):
        raise RuntimeError(f'OCCT could not write the STL {path}')


########################################
# Subshapes


def _subshapes(shape, kind, cast):
    found = _ShapeMap()
    TopExp.MapShapes_s(shape, kind, found)
    return [cast(found.FindKey(index))
            for index in range(1, found.Extent() + 1)]


def _solids(shape):
    return _subshapes(shape, TopAbs_SOLID, _to_solid)


def _faces(shape):
    return _subshapes(shape, TopAbs_FACE, _to_face)


def _vertices(shape):
    return _subshapes(shape, TopAbs_VERTEX, _to_vertex)


def _edges(shape):
    """Every edge but the degenerated ones, which have no length."""
    return [edge for edge in _subshapes(shape, TopAbs_EDGE, _to_edge)
            if not BRep_Tool.Degenerated_s(edge)]


def _copy(shape):
    """A private exact copy, geometry included, triangulation not."""
    return BRepBuilderAPI_Copy(shape, True, False).Shape()


########################################
# Composition


def placed_shape(shape, matrix):
    """`shape` placed by the framework's composed 4x4 `matrix`.

    The upper three rows are sent to OCCT as the exact IEEE-754 values the
    matrix holds, with no tolerance or rounding of its own; the result is
    a new shape and the argument is unchanged. Uncached: a caller placing
    one shape by one matrix repeatedly keeps its own memo.
    """
    values = tuple(float(matrix[row, column])
                   for row in range(3) for column in range(4))
    transform = gp_Trsf()
    transform.SetValues(*values)
    return BRepBuilderAPI_Transform(as_shape(shape), transform, True).Shape()


def _boolean(operation, first, second, first_name, second_name):
    algorithm = {
        'intersection': BRepAlgoAPI_Common,
        'fusion': BRepAlgoAPI_Fuse,
    }[operation]()
    try:
        # OCCT's default Boolean can amend its argument subshapes in place.
        # Keep that result mode: its protected mode gave an invalid common on
        # a real Curta pose where the default result is valid. Instead give
        # the default kernel private exact copies of both reusable operands.
        left, right = _copy(first), _copy(second)
        arguments = _ShapeList()
        arguments.Append(left)
        tools = _ShapeList()
        tools.Append(right)
        algorithm.SetArguments(arguments)
        algorithm.SetTools(tools)
        algorithm.SetRunParallel(True)
        algorithm.Build()
        if not algorithm.IsDone():
            raise RuntimeError('kernel reported not-done')
        return algorithm.Shape()
    except Exception as error:
        raise RuntimeError(
            f"B-rep {operation} failed for {first_name} and "
            f"{second_name}: {error}"
        ) from error


def fuse_shapes(first, second, first_name, second_name):
    """The native fuse of two placed shapes, on private copies of both."""
    return _boolean('fusion', as_shape(first), as_shape(second),
                    first_name, second_name)


########################################
# Comparison and measurement


def intersect_shapes(first, second, first_name, second_name):
    """Intersect native shapes; refuse a witnessed false-empty OCCT common.

    This is the shape-level entry point for B-rep project diagnostics as well
    as managed assertions.  A finite native section/interior search catches
    *demonstrated* contradictory empties only when the witness is resolved
    beyond native face tolerances and its six axis neighbours, at half its
    smaller distance to the two solids' faces, are inside both too; no
    witness is not a universal certificate that every OCCT Boolean is
    correct.  The search asks the operand with fewer faces first, and skips
    a point whose nearest boundary point shows it outside, or on the
    boundary of, every solid of either operand, without asking the other
    operand's classifiers there.  No mesh fallback,
    fuzzy tolerance or replacement volume is used.
    """
    first, second = as_shape(first), as_shape(second)
    common = _boolean('intersection', first, second, first_name, second_name)
    if _solids(common):
        return common
    for name, shape in ((first_name, first), (second_name, second)):
        volume = _inside_out(shape)
        if volume is not None:
            raise BrepCommonVerificationError(
                f'B-rep common of {first_name} and {second_name} was empty '
                f'and cannot be verified: {name} is inside out (signed '
                f'volume {volume:.1f} mm3), so its classifier reads every point '
                f'as inside. No overlap volume was inferred.')
    try:
        witness = _false_empty_witness(first, second)
    except Exception as error:
        raise BrepCommonVerificationError(
            f'B-rep common of {first_name} and {second_name} was empty, '
            f'but its independent native-interior check failed: {error}') from error
    if witness is not None:
        raise BrepCommonInconsistency(
            f'B-rep common of {first_name} and {second_name} was empty '
            f'despite a point strictly inside both native solids: '
            f'{witness}. No overlap volume was inferred.')
    return common


def _inside_out(shape):
    """The signed volume of the first inside-out solid of `shape`, or None
    when every solid is right side out.

    OCCT's solid classifier decides inside from the face orientations, so
    a solid published with its faces pointing inward, whose signed volume
    is negative, reads every point as inside it. No classifier verdict is
    taken on such a solid: the empty-common guard refuses it by name and
    the containment guard declines (change
    `an-inside-out-operand-is-refused-by-name`).
    """
    for solid in _solids(as_shape(shape)):
        properties = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, properties)
        if properties.Mass() < 0:
            return properties.Mass()
    return None


def _distance(first, second):
    """The minimal distance between two shapes, measured as CadQuery's
    `Shape.distance` measures it.

    Built empty and performed after its flags are set: the two-shape
    constructor performs at once, and a flag set on it afterwards governs
    nothing (change `distance-asks-the-kernel-threaded`).
    """
    calculation = BRepExtrema_DistShapeShape()
    calculation.LoadS1(first)
    calculation.LoadS2(second)
    calculation.SetFlag(Extrema_ExtFlag_MIN)
    calculation.SetMultiThread(True)
    calculation.Perform()
    return calculation.Value()


def _resolved_interior(solid, point):
    """The point's margin in `solid`: its smallest distance to the solid's
    faces, or None when it lies within some face's native tolerance.

    A zero-tolerance classifier can report IN for a rounded point actually
    on a contact face.  The tolerance belongs to the B-rep's uncertainty,
    not to an overlap verdict: this only decides whether a candidate is
    reliable enough to contradict an empty Boolean.  No face comes closer
    to the point than its margin, so every point of the ball of that
    radius has the point's true state.
    """
    faces = _faces(solid)
    if not faces:
        raise RuntimeError('classified solid has no boundary faces')
    vertex = BRepBuilderAPI_MakeVertex(
        gp_Pnt(point.X(), point.Y(), point.Z())).Vertex()
    margin = math.inf
    for face in faces:
        tolerance = BRep_Tool.Tolerance_s(face)
        distance = _distance(face, vertex)
        if not (math.isfinite(tolerance) and tolerance >= 0 and
                math.isfinite(distance) and distance >= 0):
            raise RuntimeError('invalid native face tolerance or distance')
        if distance <= tolerance:
            return None
        margin = min(margin, distance)
    return margin


def _boundary(solid):
    """What `_nearest_side` reads of `solid`: one box per face, its faces,
    the faces meeting at each of its edges, and the plane or cylinder each
    planar or cylindrical face lies in.

    Each face is the face as explored from the solid itself, so its
    orientation is composed through the solid's and its shell's, and its
    normal points out of the solid whatever orientation the shell is
    stored with.  The boxes are `face_bounds`'s, in the face map's order:
    ``BRepBndLib.Add_s(face, box, False)``, the surface's own extent plus
    its tolerance, never a triangulation, so each encloses its face and a
    point's distance to it is a lower bound on the point's distance to the
    face.  A void box is taken as unbounded, so its face is never passed
    over.  An ``(F, 2, 3)`` array.

    A face lies in its surface, so a point's distance to the plane, or to
    the cylinder, a face lies in is a lower bound on its distance to the
    face as well, short by at most the largest tolerance of the face's
    edges and vertices, which may stand that far off the surface; that
    tolerance is kept with the surface and taken off the bound.  Planes are
    ``(indices, origins, unit normals, tolerances)``, cylinders
    ``(indices, axis points, unit axis directions, radii, tolerances)``; a
    face of another surface type, or whose surface does not read finite,
    has its box alone.
    """
    faces = _ShapeMap()
    TopExp.MapShapes_s(solid, TopAbs_FACE, faces)
    boxes = np.empty((faces.Extent(), 2, 3), dtype=np.float64)
    planes, cylinders = [], []
    for index in range(faces.Extent()):
        face = _to_face(faces.FindKey(index + 1))
        box = Bnd_Box()
        BRepBndLib.Add_s(face, box, False)
        if box.IsVoid():
            boxes[index, 0, :], boxes[index, 1, :] = -math.inf, math.inf
        else:
            xmin, ymin, zmin, xmax, ymax, zmax = _box_limits(box)
            boxes[index, 0, :] = (xmin, ymin, zmin)
            boxes[index, 1, :] = (xmax, ymax, zmax)
        surface = BRepAdaptor_Surface(face)
        kind = surface.GetType()
        if kind == GeomAbs_Plane:
            axis = surface.Plane().Axis()
            known = [index, axis.Location().XYZ(), axis.Direction().XYZ()]
            into = planes
        elif kind == GeomAbs_Cylinder:
            cylinder = surface.Cylinder()
            axis = cylinder.Axis()
            known = [index, axis.Location().XYZ(), axis.Direction().XYZ(),
                     cylinder.Radius()]
            into = cylinders
        else:
            continue
        known[1:3] = [(xyz.X(), xyz.Y(), xyz.Z()) for xyz in known[1:3]]
        known.append(max(BRep_Tool.Tolerance_s(face),
                         BRep_Tool.MaxTolerance_s(face, TopAbs_EDGE),
                         BRep_Tool.MaxTolerance_s(face, TopAbs_VERTEX)))
        if all(math.isfinite(value) for value in np.hstack(known[1:])):
            into.append(known)
    edge_faces = _EdgeFaceMap()
    TopExp.MapShapesAndUniqueAncestors_s(solid, TopAbs_EDGE, TopAbs_FACE,
                                         edge_faces)

    def columns(rows):
        if not rows:
            return None
        indices, *rest = zip(*rows)
        return (np.array(indices, dtype=np.intp),
                *(np.array(column, dtype=np.float64) for column in rest))

    return boxes, faces, edge_faces, columns(planes), columns(cylinders)


def _nearest_side(boundary, point):
    """The side of a solid `point` lies on, read from the solid's nearest
    boundary point: 'out', 'in', 'on' (within the native tolerance of a
    face there), or None when the reading is undecided.

    `boundary` is the solid's `_boundary`. Each face's bound is the larger
    of the point's distance to its box and, for a face lying in a plane or
    a cylinder, the point's distance to that surface less the face's
    tolerance there; each is a lower bound on the point's distance to the
    face. The faces are visited in ascending bound, each by one extrema
    from the point to that face alone (never to the solid, which would
    classify the point at a classifier's cost), and the visit stops at the
    first bound not below the nearest face found: no face left can come
    closer. The nearest face's extrema gives the distance `d` and each
    nearest boundary point `q`. The open ball of radius `d` about the
    point meets no face, so the point's side is the side `q`'s
    neighbourhood shows: at `q` inside a face, the face's outward normal;
    at `q` inside an edge two faces meet, or a seam's face meets twice,
    the sum of their outward normals there, which points out of a convex
    edge and into a concave one. Undecided: `q` at a vertex or on any
    other edge, an edge degenerated or not same-parameter, a failed or
    empty extrema on any face visited, a distance or tolerance not
    finite, a vanishing normal, nearest points that disagree, or a sign
    not clear of the tangent directions. The
    witness search takes 'out' and 'on' as no candidate and asks the
    classifier otherwise (change `witness-on-a-touching-pair`).
    """
    boxes, faces, edge_faces, planes, cylinders = boundary
    at = np.array((point.X(), point.Y(), point.Z()))
    gaps = np.maximum(np.maximum(boxes[:, 0, :] - at, at - boxes[:, 1, :]),
                      0.0)
    reaches = np.sqrt(np.einsum('ij,ij->i', gaps, gaps))
    if planes is not None:
        indices, origins, normals, tolerances = planes
        off = np.abs(np.einsum('ij,ij->i', at - origins, normals))
        reaches[indices] = np.maximum(reaches[indices], off - tolerances)
    if cylinders is not None:
        indices, points, directions, radii, tolerances = cylinders
        offsets = at - points
        along = np.einsum('ij,ij->i', offsets, directions)
        radial = offsets - along[:, None] * directions
        off = np.abs(np.sqrt(np.einsum('ij,ij->i', radial, radial)) - radii)
        reaches[indices] = np.maximum(reaches[indices], off - tolerances)
    vertex = BRepBuilderAPI_MakeVertex(point).Vertex()
    distance, nearest = math.inf, None
    for index in np.argsort(reaches, kind='stable'):
        if not reaches[index] < distance:
            break
        extrema = BRepExtrema_DistShapeShape()
        extrema.LoadS1(vertex)
        extrema.LoadS2(faces.FindKey(int(index) + 1))
        extrema.SetFlag(Extrema_ExtFlag_MIN)
        extrema.Perform()
        if not extrema.IsDone() or extrema.NbSolution() < 1:
            return None
        value = extrema.Value()
        if not (math.isfinite(value) and value >= 0):
            return None
        if value < distance:
            distance, nearest = value, extrema
    if nearest is None:
        return None
    sides = {_side_at(nearest, solution, distance, point, faces, edge_faces)
             for solution in range(1, nearest.NbSolution() + 1)}
    return sides.pop() if len(sides) == 1 else None


def _side_at(extrema, solution, distance, point, faces, edge_faces):
    """`_nearest_side`'s reading at one nearest boundary point."""
    support = extrema.SupportOnShape2(solution)
    kind = extrema.SupportTypeShape2(solution)
    if kind == BRepExtrema_SupportType.BRepExtrema_IsInFace:
        index = faces.FindIndex(support)
        if not index:
            return None
        sheets = [(_to_face(faces.FindKey(index)),
                   *extrema.ParOnFaceS2(solution))]
        # Off the normal by more than about 25 degrees is not clear.
        clear = .9
    elif kind == BRepExtrema_SupportType.BRepExtrema_IsOnEdge:
        edge = _to_edge(support)
        index = edge_faces.FindIndex(edge)
        if (not index or BRep_Tool.Degenerated_s(edge) or
                not BRep_Tool.SameParameter_s(edge)):
            return None
        adjacent = [_to_face(face)
                    for face in edge_faces.FindFromIndex(index)]
        if len(adjacent) == 1 and BRep_Tool.IsClosed_s(edge, adjacent[0]):
            adjacent *= 2  # a seam: its face on both sides
        if len(adjacent) != 2:
            return None
        (parameter,) = extrema.ParOnEdgeS2(solution)
        sheets = []
        for face in adjacent:
            pcurve = BRep_Tool.CurveOnSurface_s(edge, face, 0.0, 0.0)
            if pcurve is None:
                return None
            uv = pcurve.Value(parameter)
            sheets.append((face, uv.X(), uv.Y()))
        clear = .1
    else:
        return None
    for face, _u, _v in sheets:
        tolerance = BRep_Tool.Tolerance_s(face)
        if not (math.isfinite(tolerance) and tolerance >= 0):
            return None
        if distance <= tolerance:
            return 'on'
    outward = gp_Vec(0, 0, 0)
    for face, u, v in sheets:
        normal = gp_Vec()
        BRepGProp_Face(face).Normal(u, v, gp_Pnt(), normal)
        magnitude = normal.Magnitude()
        if not (math.isfinite(magnitude) and magnitude > 1e-12):
            return None
        outward.Add(normal.Divided(magnitude))
    size = outward.Magnitude()
    away = gp_Vec(extrema.PointOnShape2(solution), point)
    length = away.Magnitude()
    if not (size > 1e-9 and math.isfinite(length) and length > 0):
        return None
    cosine = away.Dot(outward) / (length * size)
    if not abs(cosine) >= clear:
        return None
    return 'out' if cosine > 0 else 'in'


def _length(edge):
    return GCPnts_AbscissaPoint.Length_s(BRepAdaptor_Curve(edge))


def _position_at(edge, fraction):
    """The point at `fraction` of the edge's arc length, as `(x, y, z)`."""
    curve = BRepAdaptor_Curve(edge)
    length = GCPnts_AbscissaPoint.Length_s(curve)
    parameter = GCPnts_AbscissaPoint(
        curve, length * fraction, curve.FirstParameter()).Parameter()
    point = curve.Value(parameter)
    return (point.X(), point.Y(), point.Z())


def _false_empty_witness(first, second):
    """Return one strict shared-interior point, or None after bounded probes.

    The section locates *candidate* boundary crossings, not material.  A
    positive witness needs one offset point classified TopAbs_IN in a solid
    on EACH side at zero tolerance and separated beyond each native face
    tolerance, whose six axis neighbours at half its smaller margin in the
    two solids are classified TopAbs_IN in both as well.  No face lies
    within that margin, so a neighbour classified outside proves a reading
    wrong; such a candidate is skipped and the search goes on.  A 3-D
    stencil avoids assuming a sphere normal, and its finite budget is
    deliberately not a completeness claim.

    At each point the classifiers of the operand with fewer faces are asked
    first, the first operand's on a tie.  For a point inside it, the
    point's side of each solid of both operands is read from that solid's
    nearest boundary point (`_nearest_side`) before the other operand's
    classifiers are asked: a solid the point reads outside, or on the
    boundary of, holds no candidate there, and a point no solid of an
    operand can hold is skipped.  On a touching pair that spares the
    slower classifier every point; a side reading never makes a point
    count (change `witness-on-a-touching-pair`).
    """
    solids1, solids2 = _solids(first), _solids(second)
    if not solids1 or not solids2:
        return None
    # The independent witness must not amend either caller-owned input.
    # Keep the same default Section mode as the primary Boolean.
    left, right = _copy(first), _copy(second)
    section = BRepAlgoAPI_Section(left, right, False)
    section.Build()
    if not section.IsDone():
        raise RuntimeError('OCCT section reported not-done')
    crossing = section.Shape()
    if crossing.IsNull():
        raise ValueError('Null TopoDS_Shape object')
    edges = _edges(crossing)
    if not edges:
        return None
    spans = []
    for shape in (first, second):
        low, high = bounds(shape)
        spans.extend(span for span in (high[0] - low[0], high[1] - low[1],
                                       high[2] - low[2])
                     if span > 0 and math.isfinite(span))
    if not spans:
        return None
    scale = min(spans)
    steps = (scale * 1e-4, scale * 1e-3, scale * 1e-2)
    directions = [tuple(value / math.sqrt(sum(one * one for one in direction))
                        for value in direction)
                  for direction in product((-1, 0, 1), repeat=3)
                  if any(direction)]
    classifiers1 = [BRepClass3d_SolidClassifier(solid) for solid in solids1]
    classifiers2 = [BRepClass3d_SolidClassifier(solid) for solid in solids2]

    def classified_in(classifier, point):
        classifier.Perform(point, 0.0)
        # OCCT's Rejected() is a successful outside-by-rejection result,
        # not a failed classification. UNKNOWN is genuinely undecided.
        if classifier.Rejected():
            return False
        state = classifier.State()
        if state == TopAbs_UNKNOWN:
            raise RuntimeError('OCCT solid classifier returned UNKNOWN')
        return state == TopAbs_IN

    # The operand with fewer faces is asked first, the first on a tie: a
    # point outside it costs one cheap classification.
    operands = (list(zip(classifiers1, solids1)),
                list(zip(classifiers2, solids2)))
    faces1 = sum(len(_faces(solid)) for solid in solids1)
    faces2 = sum(len(_faces(solid)) for solid in solids2)
    cheap, dear = (1, 0) if faces2 < faces1 else (0, 1)
    boundaries = {}

    def may_hold(operand, index, point):
        # False when the point's nearest boundary point in that solid shows
        # it outside or on the boundary: no candidate there.
        if (operand, index) not in boundaries:
            boundaries[operand, index] = _boundary(operands[operand][index][1])
        return _nearest_side(boundaries[operand, index], point) not in (
            'out', 'on')

    def holders(point):
        # Each operand's (classifier, solid) pairs that can hold a witness
        # at the point, the first operand's first, or None: the cheaper
        # operand's classifiers, then the side readings, then the other
        # operand's classifiers over the solids left.
        held = {cheap: [index for index, (classifier, _solid)
                        in enumerate(operands[cheap])
                        if classified_in(classifier, point)]}
        if not held[cheap]:
            return None
        left = [index for index in range(len(operands[dear]))
                if may_hold(dear, index, point)]
        if not left:
            return None
        held[cheap] = [index for index in held[cheap]
                       if may_hold(cheap, index, point)]
        if not held[cheap]:
            return None
        held[dear] = [index for index in left
                      if classified_in(operands[dear][index][0], point)]
        if not held[dear]:
            return None
        return tuple([operands[operand][index] for index in held[operand]]
                     for operand in (0, 1))

    def resolved(candidates, point):
        margins = [(classifier, _resolved_interior(solid, point))
                   for classifier, solid in candidates]
        return [(classifier, margin) for classifier, margin in margins
                if margin is not None]

    def corroborated(coords, classifier1, classifier2, margin):
        # Every point within `margin` has the candidate's true state in
        # both solids, so its neighbours at half of it must read IN too.
        for axis in range(3):
            for sign in (1, -1):
                probe = list(coords)
                probe[axis] += sign * margin / 2
                probe = gp_Pnt(*probe)
                if not (classified_in(classifier1, probe) and
                        classified_in(classifier2, probe)):
                    return False
        return True

    for edge in edges[:8]:
        if _length(edge) <= 0:
            continue
        for fraction in (.25, .5, .75):
            at = _position_at(edge, fraction)
            for step in steps:
                for direction in directions:
                    coords = tuple(at[i] + step * direction[i]
                                   for i in range(3))
                    point = gp_Pnt(*coords)
                    held = holders(point)
                    if held is None:
                        continue
                    candidates1, candidates2 = held
                    margins1 = resolved(candidates1, point)
                    if not margins1:
                        continue
                    margins2 = resolved(candidates2, point)
                    if any(corroborated(coords, classifier1, classifier2,
                                        min(margin1, margin2))
                           for classifier1, margin1 in margins1
                           for classifier2, margin2 in margins2):
                        return coords
    return None


def solid_count(shape):
    """The number of solids in `shape`."""
    return len(_solids(as_shape(shape)))


def solid_volume(shape):
    """The sum of the volumes of the solids in `shape`."""
    total = 0
    for solid in _solids(as_shape(shape)):
        properties = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, properties)
        total += properties.Mass()
    return total


def bounds(shape):
    """The shape's optimal axis-aligned bounding box, as
    `((xmin, ymin, zmin), (xmax, ymax, zmax))`."""
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box)
    xmin, ymin, zmin, xmax, ymax, zmax = _box_limits(box)
    return ((xmin, ymin, zmin), (xmax, ymax, zmax))


def face_bounds(shape):
    """One local AABB per face of `shape`, in the kernel's face order.

    Each is taken with ``BRepBndLib.Add_s(face, box, False)`` -- OCCT's own
    tolerance enlargement, no triangulation. ``useTriangulation=False``
    keeps a face box a pure function of the parametric surface: with ``True``
    the box would depend on whether a triangulation happens to be attached
    and at what deflection, which an STL export or a viewer read can
    change on a shape a caller is already holding. It is also conservative
    by construction -- bounding a face from its surface's own
    poles/parametric bounds plus its tolerance is outward-only slack,
    never inward -- where `bounds` instead calls ``AddOptimal_s``, a
    tighter but slower route unnecessary for a superset test.

    Returns an ``(F, 2, 3)`` float64 array, ``(0, 2, 3)`` for a shape with
    no faces.
    """
    faces = _faces(shape)
    boxes = np.empty((len(faces), 2, 3), dtype=np.float64)
    for index, face in enumerate(faces):
        box = Bnd_Box()
        BRepBndLib.Add_s(face, box, False)
        xmin, ymin, zmin, xmax, ymax, zmax = _box_limits(box)
        boxes[index, 0, :] = (xmin, ymin, zmin)
        boxes[index, 1, :] = (xmax, ymax, zmax)
    return boxes


def _representative_points(solids):
    """One point per solid of ``solids`` -- its first vertex -- or ``None``
    if any solid carries no vertex at all (a full torus is the realistic
    case): the guard does not invent a representative."""
    points = []
    for solid in solids:
        vertices = _vertices(solid)
        if not vertices:
            return None
        point = BRep_Tool.Pnt_s(vertices[0])
        points.append(gp_Pnt(point.X(), point.Y(), point.Z()))
    return points


def _classified_out(points, partner_solids, tolerance):
    """``True`` iff every point in ``points`` classifies strictly outside
    every solid in ``partner_solids``.

    One classifier is loaded per SOLID of the partner -- never one loaded
    from a compound, since `BRepClass3d_SolidClassifier` is specified for
    a solid and the containment proof rests on that -- and `Perform` is
    called once per representative point against it. A rejected
    classification, an OCCT exception, or any state other than outside
    declines the whole guard rather than being treated as a pass.
    """
    for partner_solid in partner_solids:
        try:
            classifier = BRepClass3d_SolidClassifier(partner_solid)
            for point in points:
                classifier.Perform(point, tolerance)
                if classifier.Rejected() or classifier.State() != TopAbs_OUT:
                    return False
        except Exception:
            return False
    return True


def mutually_outside(first, second):
    """The containment guard (ADR-092, step 3): ``True`` iff no solid of
    either placed shape lies inside, or on the boundary of, any solid of
    the other.

    Both directions are required and neither is redundant: a shape wholly
    inside the other has boundaries that do not meet either, so only the
    CONTAINED shape's own representative points reveal it. Declines (never
    a wrong answer) on a shape with no solids on either side -- there is
    then nothing to load a classifier from -- a solid with no vertex, or
    an inside-out solid, whose classifier would read every point as inside.
    """
    solids1 = _solids(first)
    solids2 = _solids(second)
    if not solids1 or not solids2:
        return False
    if _inside_out(first) is not None or _inside_out(second) is not None:
        return False
    points1 = _representative_points(solids1)
    points2 = _representative_points(solids2)
    if points1 is None or points2 is None:
        return False
    tolerance = Precision.Confusion_s()
    return (_classified_out(points1, solids2, tolerance)
            and _classified_out(points2, solids1, tolerance))
