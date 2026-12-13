# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""The build123d leaves: `Build123dNode`, `Build123dSheetNode`,
`Build123dBentSheetNode`, and the reducer of `Svg` artwork.

One module per technology (the `node-model` capability): the three node
types and the artwork reducer drive the one kernel, build123d, so they share
one address, `machinome.node.build123d`, and one extra,
`machinome[build123d]`. They stay distinct types -- a `Build123dNode`
renders a solid it authored, a sheet part's solid is derived from its
authored profile, and a bent sheet's solid and flat are derived from the
folded sheet it authored.

build123d itself is imported inside the functions that use it, never at
import: importing build123d costs about 2.4 seconds, which a project that
names this module only to declare a node, or never builds an artwork,
should not pay. One class statement is the exception: defining a subclass
of `Build123dBentSheetNode` imports build123d there, to refuse an
environment without its sheet-metal operations, in a module that imports
build123d anyway to fold the sheet.
"""

import importlib.metadata
import logging
import math
import sys
from collections import namedtuple

from machinome.engine import require_brep_engine
from machinome.extras import require_extra
from machinome.node.brep_leaf import BrepLeafNode
from machinome.node.sheet_leaf import SheetLeafNode

# Refused here, without the `build123d` extra, by the line that installs
# it; the check imports nothing.
require_extra('build123d',
              'machinome.node.build123d (Build123dNode, Build123dSheetNode, '
              'the Svg artwork reducer)',
              'build123d')


def build123d_shape(rendered):
    """The kernel shape of a build123d render result, or None if
    ``rendered`` did not come from build123d.

    build123d is a front end over OCCT: every object of it wraps a single
    TopoDS_Shape, exposed as ``.wrapped``, which is the B-rep engine's
    currency itself (ADR-160). Taking that shape is therefore the whole
    conversion, and every consumer after it -- placement, fuse, common,
    BREP persistence, volume -- needs no backend special case, so a fusion
    may freely mix build123d with any other B-rep backend.

    build123d is recognised by module name rather than imported.
    ``machinome.node`` imports no node type's module, each is imported
    only when a project imports it, and importing build123d costs about 1.6
    seconds, which a project modelling in another backend should not pay.

    A builder is not itself geometry: ``with BuildPart() as part:`` is
    build123d's headline idiom, and returning the builder rather than its
    ``.part`` is the first mistake a user makes, so the finished part is
    taken. Returning None rather than raising leaves the diagnosis to
    Build123dNode.validate(), which can name the node.
    """
    if not type(rendered).__module__.startswith('build123d'):
        return None
    if not hasattr(rendered, 'wrapped'):
        rendered = getattr(rendered, 'part', None)
    return getattr(rendered, 'wrapped', None)


class Build123dNode(BrepLeafNode):
    """
    Represents a 3D object created using the build123d tool.

    build123d is a boundary-representation backend over the same OCCT that
    CadQueryNode uses, so the B-rep leaf contract -- brep, shape(),
    present() -- is BrepLeafNode's. What is build123d's own is the namespace
    and the solid-shaped-result rule below.

    Note that this module never imports build123d. See build123d_shape().
    """

    namespace = 'build123d'

    def shape_from_rendered(self, rendered):
        return build123d_shape(rendered)

    def validate(self, rendered):
        """Reject anything but a solid, on top of the inherited list and
        namespace checks.

        The namespace cannot carry this adapter alone. build123d's solids,
        sketches and curves are all under the `build123d` namespace -- Part
        and Compound in build123d.topology.composite, Solid in
        build123d.topology.three_d, but also Rectangle in
        build123d.objects_sketch and Line in build123d.objects_curve -- so
        `namespace` admits a sketch as readily as a part. Left to itself, a
        returned sketch would fail later and far less legibly, inside the STL
        export.

        The check stays here rather than on BrepLeafNode because it is not
        the B-rep leaf contract's: a CadQuery render is legitimately a
        Workplane, which is not a solid until shape_from_rendered unwraps
        it. The solids are counted by the B-rep engine.
        """
        super().validate(rendered)

        shape = build123d_shape(rendered)
        if shape is None or not require_brep_engine(
                f'B-rep leaf {self.name}',
                'its render result is checked for a solid'
                ).solid_count(shape):
            raise Exception(
                f"{self.name} is a Build123dNode and should render a "
                f"build123d solid -- a Part, Solid or Compound, or a builder "
                f"whose .part is one -- not {type(rendered).__name__}"
            )


# How far off the XY plane a profile may sit and still count as on it.
# Loose enough for the rounding a placement composes, tight enough that a
# profile authored on another plane is caught.
_PLANE_TOLERANCE = 1e-6


def _export_dxf(face, path):
    """Write one validated planar face as a nominal cut file at `path`.

    Nominal: the authored profile at model scale, in millimeters, with no
    kerf or other machine compensation. Compensation is a property of a
    machine and a material, not of the part, and the persisted BREP keeps
    the exact profile available to a future offsetting exporter.

    build123d's own DXF exporter is used rather than a tessellation, so a
    circular hole reaches the cutter as a circle at its modelled radius
    instead of a polygon that would cut tight.

    Deliberately a private, single-purpose function rather than a method:
    it converts a validated face to a file and knows nothing about nodes,
    so a second sheet backend can be given its own without either growing
    a backend switch (ADR-047's pattern). It writes bytes and nothing else:
    the sheet base publishes the file, stamped and recorded, through
    `publish_artifact` -- what is written is build123d's business, how it
    is published the core's.
    """
    import build123d as b3d

    exporter = b3d.ExportDXF(unit=b3d.Unit.MM)
    exporter.add_shape(face)
    exporter.write(path)


class Build123dSheetNode(SheetLeafNode):
    """A sheet part authored as a build123d profile.

    The whole adapter is the backend-specific hooks SheetLeafNode declares
    -- reduce a profile result to its planar faces, say whether a face lies
    on the XY plane, extrude it, write it as a cut file. The contract around
    them is the sheet base's, and the B-rep leaf contract under that is
    BrepLeafNode's: the
    extrusion is an ordinary build123d Part, so namespace validation,
    the rewrap to the engine's currency, and the STL/BREP writes are the
    ones every other B-rep adapter already goes through.

    This is not a Build123dNode, though both are defined in this module.
    Both drive build123d, but a Build123dNode renders a solid it authored,
    while a sheet part's solid is derived and only its profile is
    authored -- and the two must stay distinct types, since `isinstance`
    distinguishes them that way.

    Like Build123dNode, it imports build123d only inside the hooks that use
    it, never at import time.
    """

    namespace = 'build123d'

    def profile(self):
        """The part's cut profile: a build123d `Sketch`, a `Face`, or a
        `BuildSketch` builder holding one."""
        raise NotImplementedError(
            f"{self.__class__} is a Build123dSheetNode and must implement "
            "profile(), returning a build123d sketch, face or BuildSketch")

    def profile_faces(self, profile):
        """The planar faces of a build123d profile result.

        Empty for anything that is not a planar 2D object, so the sheet
        base can name the type the node produced: a solid has solids, a
        curve has no faces at all, and a foreign object is not build123d's.
        A solid is the interesting rejection -- Build123dNode would accept
        it, and its six planar faces would otherwise read as six parts.

        A builder is not itself geometry. `with BuildSketch() as sketch:`
        is build123d's headline sketch idiom, so the finished `.sketch` is
        taken, exactly as Build123dNode takes a builder's `.part`.
        """
        if not type(profile).__module__.startswith('build123d'):
            return []
        if not hasattr(profile, 'wrapped'):
            profile = getattr(profile, 'sketch', None)
        if getattr(profile, 'wrapped', None) is None:
            return []
        if profile.solids() or profile.shells():
            return []
        return [face for face in profile.faces() if face.is_planar]

    def lies_on_xy_plane(self, face):
        normal = face.normal_at()
        if abs(abs(normal.Z) - 1) > _PLANE_TOLERANCE:
            return False
        box = face.bounding_box()
        return (abs(box.min.Z) <= _PLANE_TOLERANCE
                and abs(box.max.Z) <= _PLANE_TOLERANCE)

    def extrude(self, face):
        """The profile swept along +Z by the thickness.

        The direction is given explicitly rather than left to the face's
        own normal, so a profile authored with a reversed normal still
        yields the part the contract promises: from the XY plane up to
        Z = thickness.
        """
        import build123d as b3d

        return b3d.extrude(face, amount=self.thickness, dir=(0, 0, 1))

    def write_dxf(self, face, path):
        _export_dxf(face, path)


##############################################
# The bent sheet

#: The build123d names a bent sheet folds and unfolds with, first released
#: in build123d 0.14.0, which needs OCP 8.0. Machinome declares build123d
#: 0.10 on OCP 7.8, which has none of them.
_SHEET_OPERATIONS = ('BuildSheet', 'SheetMetalParameters', 'unfold')

#: The flat file's layers, in the order they are added, each with the
#: colour index it is drawn in. The layer's name is its only meaning; the
#: colour is a viewing aid.
_FLAT_LAYERS = (('CUT', 7), ('BEND_UP', 5), ('BEND_DOWN', 1), ('NOTES', 8))

#: The height of a note on the flat, in millimetres.
_NOTE_HEIGHT = 2.5

#: The most decimals a note writes: a hundredth of a degree and a
#: micrometre, ten times finer than the tenth of a degree and the hundredth
#: of a millimetre a press brake is set to, so no value stated for one is
#: rounded into another, while the kernel's own noise is.
_ANGLE_PLACES = 2
_LENGTH_PLACES = 3

#: One folded sheet's derived forms: the solid, the one cut face of the
#: flat, the bends (build123d's `UnfoldedFace` of each bend strip) and the
#: parameters both were derived with.
_Development = namedtuple('_Development', 'solid cut bends parameters')


def _require_sheet_operations(cls):
    """build123d, when it has the sheet-metal operations; otherwise the
    refusal of `cls`, naming the versions it needs and those found."""
    import build123d as b3d

    if all(hasattr(b3d, name) for name in _SHEET_OPERATIONS):
        return b3d
    # OCP is read where build123d has already loaded it, not imported: this
    # package names one kernel, build123d (`kernel-extras`).
    binding = sys.modules.get('OCP')
    found = (f"build123d {importlib.metadata.version('build123d')} on OCP "
             f"{getattr(binding, '__version__', 'of an unknown version')}")
    raise ImportError(
        f"{cls.__module__}.{cls.__qualname__} cannot be defined: a "
        f"Build123dBentSheetNode folds and unfolds its sheet with "
        f"build123d's sheet-metal operations (BuildSheet, "
        f"SheetMetalParameters, unfold), first released in build123d "
        f"0.14.0, which needs OCP 8.0. This environment has {found}, which "
        f"lack them. Machinome declares build123d 0.10 and OCP 7.8 and "
        f"installs neither version a bent sheet needs; a bent sheet folds "
        f"in an environment its owner has moved to build123d 0.14 and OCP "
        f"8.0.")


def _declared_sheet_parameters(cls, parameters_type):
    """Every `SheetMetalParameters` object `cls` sees, as `(class,
    attribute, value)`, in method resolution order.

    What the class sees is each attribute of each class of its method
    resolution order, a plain mixin's included, that no earlier class
    already holds, as `_collect_app` (`machinome.node.declarative`) walks
    for an `App`: a subclass binding its base's name to anything else does
    not see the base's object. One object under two names is one
    declaration.
    """
    seen = set()
    found = []
    for klass in cls.__mro__:
        for attribute, value in vars(klass).items():
            if attribute in seen:
                continue
            seen.add(attribute)
            if (isinstance(value, parameters_type)
                    and not any(value is held for _, _, held in found)):
                found.append((klass, attribute, value))
    return found


def _declared(declaration):
    """A declaration as written: `Hood.stock = SheetMetalParameters(...)`."""
    klass, attribute, value = declaration
    return f'{klass.__name__}.{attribute} = {value!r}'


def _develop(node, rendered):
    """The sheet `node` rendered, thickened and unfolded, or the refusal
    naming the node. Raised before any artifact is written: the node's
    validation asks for it first."""
    import build123d as b3d

    label = f'{node.name} ({type(node).__qualname__})'
    declaration = type(node)._bent_sheet_declaration

    if isinstance(rendered, b3d.BuildSheet):
        if declaration is not None:
            raise TypeError(
                f'{label} returned a BuildSheet builder and also declares '
                f'{_declared(declaration)}: a builder carries its own '
                f'thickness, K-factor and reference surface, so a class '
                f'whose render() returns one declares no '
                f'SheetMetalParameters. Remove the declaration, or return '
                f'the folded Shell.')
        sheet = rendered.sheet
        parameters = rendered.sheet_parameters
        if not sheet.faces():
            raise ValueError(
                f'{label} returned a BuildSheet builder that holds no sheet.')
        if not isinstance(sheet, b3d.Shell):
            held = (f'{len(sheet.shells())} sheets, one per placement'
                    if isinstance(sheet, b3d.Compound)
                    else f'a {type(sheet).__name__}, not one Shell')
            raise ValueError(
                f'{label} returned a BuildSheet builder that holds {held}: '
                f'one bent sheet is one piece, so build each as its own '
                f'node.')
    elif isinstance(rendered, b3d.Shell):
        if declaration is None:
            raise TypeError(
                f'{label} returned a folded Shell and declares no '
                f'SheetMetalParameters: a Shell carries no thickness, '
                f'K-factor or reference surface, so declare one '
                f'SheetMetalParameters on the class, under any name, and '
                f'pass it to your sheet-metal calls; or return the '
                f'BuildSheet builder.')
        sheet = rendered
        parameters = declaration[2]
    else:
        kind = type(rendered)
        raise TypeError(
            f'{label} is a bent sheet and its render() returned '
            f'{kind.__module__}.{kind.__qualname__}: return the BuildSheet '
            f'builder the sheet was folded in, or the folded sheet as a '
            f'build123d Shell. The node makes the solid from the sheet; '
            f'render() never returns one.')

    try:
        solid = b3d.thicken(sheet, sheet_parameters=parameters)
    except Exception as error:
        raise ValueError(f'{label}: build123d could not thicken its sheet: '
                         f'{error}') from error
    solids = len(solid.solids())
    if solids != 1:
        raise ValueError(f'{label}: its sheet thickens into {solids} '
                         f'solids: one bent sheet is one piece')

    try:
        unfolded = b3d.unfold(sheet, sheet_parameters=parameters)
    except Exception as error:
        raise ValueError(f'{label}: build123d could not unfold its sheet: '
                         f'{error}') from error
    faces = unfolded.flat.faces()
    cut = faces[0]
    for face in faces[1:]:
        cut = cut.fuse(face)
    pieces = cut.clean().faces()
    if len(pieces) != 1:
        raise ValueError(f'{label}: its flat is {len(pieces)} separate '
                         f'pieces: one bent sheet is one piece')
    bends = [face for face in unfolded.face_map.values() if face.is_bend]
    return _Development(solid, pieces[0], bends, parameters)


def _note_number(value, places):
    """A number as a note writes it: in decimals, never an exponent,
    rounded to at most `places` decimals, without trailing zeros or a
    trailing point, a negative zero written `0`."""
    text = f'{value:.{places}f}'
    if '.' in text:
        text = text.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


def _reading(start, end):
    """A bend line's direction as it is read: the rotation of its note, in
    (-90, 90] degrees, and the line's unit direction that way."""
    dx, dy = end.X - start.X, end.Y - start.Y
    angle = math.degrees(math.atan2(dy, dx))
    if angle <= -90 or angle > 90:
        dx, dy = -dx, -dy
        angle = math.degrees(math.atan2(dy, dx))
    length = math.hypot(dx, dy)
    return angle, dx / length, dy / length


def _write_flat(development, path):
    """Write the flat file of one development to `path`.

    build123d's DXF exporter writes the layers, the cut face and the bend
    lines, keeping circles and arcs as such; it has no text, so ezdxf (which
    build123d writes its DXF with) then adds the notes and saves the file in
    place, its version unchanged. Bytes only: the bent sheet publishes the
    file through `publish_artifact`.
    """
    import build123d as b3d
    import ezdxf
    from ezdxf.enums import TextEntityAlignment

    exporter = b3d.ExportDXF(version='AC1027', unit=b3d.Unit.MM)
    for layer, _ in _FLAT_LAYERS:
        exporter.add_layer(layer, line_type=b3d.LineType.CONTINUOUS)
    exporter.add_shape(development.cut, layer='CUT')
    for bend in development.bends:
        exporter.add_shape(bend.bend_line,
                           layer='BEND_UP' if bend.up else 'BEND_DOWN')
    exporter.write(path)

    document = ezdxf.readfile(path)
    # The colour index of each layer, set here rather than through the
    # exporter, whose build123d 0.14 deprecates colour indexes for true
    # colours; an index is what any DXF reader shows.
    for layer, colour in _FLAT_LAYERS:
        document.layers.get(layer).dxf.color = colour
    space = document.modelspace()
    notes = {'layer': 'NOTES'}
    for bend in development.bends:
        start = bend.bend_line.start_point()
        end = bend.bend_line.end_point()
        rotation, along_x, along_y = _reading(start, end)
        point = ((start.X + end.X) / 2 - along_y * _NOTE_HEIGHT,
                 (start.Y + end.Y) / 2 + along_x * _NOTE_HEIGHT)
        text = (f'{_note_number(bend.angle, _ANGLE_PLACES)}\N{DEGREE SIGN} '
                f'R{_note_number(bend.inside_radius, _LENGTH_PLACES)}')
        space.add_text(text, height=_NOTE_HEIGHT, rotation=rotation,
                       dxfattribs=notes).set_placement(
            point, align=TextEntityAlignment.MIDDLE_CENTER)
    parameters = development.parameters
    box = development.cut.bounding_box()
    sheet_line = (
        f'Thickness {_note_number(parameters.thickness, _LENGTH_PLACES)} '
        f'mm, K-factor {_note_number(parameters.k_factor, _LENGTH_PLACES)}')
    space.add_text(sheet_line, height=_NOTE_HEIGHT,
                   dxfattribs=notes).set_placement(
        (box.min.X, box.min.Y - _NOTE_HEIGHT),
        align=TextEntityAlignment.TOP_LEFT)
    document.saveas(path)


class Build123dBentSheetNode(BrepLeafNode):
    """A part folded from sheet stock, authored as the folded part with
    build123d's sheet-metal operations.

    `render()` returns either the `BuildSheet` builder the sheet was folded
    in (Builder mode), or the folded sheet as a build123d `Shell` (Algebra
    mode). A `Shell` carries no thickness, K-factor or reference surface, so
    in Algebra mode the class declares one `SheetMetalParameters` object,
    under any attribute name, found by its type, and passes that object to
    every sheet-metal call it makes; a class returning a builder declares
    none. The bend radius is each fold's own, stated to `flange` or `bend`.

    From that one sheet the node derives both forms of the part: its solid,
    the sheet thickened by build123d, written as the `.brep` and `.stl`
    every B-rep leaf writes, and its flat, the sheet unfolded by build123d,
    written as one DXF beside them (`<basepath>.dxf`, the one path
    `kept_artifacts()` returns). The flat's layers are its meaning: `CUT`
    holds the outline and the holes, `BEND_UP` and `BEND_DOWN` the centre
    line of each bend, by the way it folds seen from above, and `NOTES` the
    text, each bend's angle and inside radius and one line with the
    thickness and the K-factor. Millimetres, 1:1, no kerf, DXF 2013.

    It needs build123d's sheet-metal operations, first released in
    build123d 0.14.0 on OCP 8.0, which Machinome does not declare: where
    they are absent, defining a subclass raises `ImportError` naming the
    versions; that check imports build123d when a subclass is defined.
    This is not a `Build123dNode` nor a `Build123dSheetNode`, and importing
    this module, or naming this class, imports no build123d.
    """

    namespace = 'build123d'

    #: The one `SheetMetalParameters` the class declares, as `(class,
    #: attribute, value)`, or None; set when each subclass is created.
    _bent_sheet_declaration = None

    def __init_subclass__(cls, **kwargs):
        """Refuse a class build123d cannot fold, or one declaring two
        parameter objects, when it is created."""
        super().__init_subclass__(**kwargs)
        b3d = _require_sheet_operations(cls)
        declared = _declared_sheet_parameters(cls, b3d.SheetMetalParameters)
        if len(declared) > 1:
            raise TypeError(
                f'{cls.__qualname__} declares two SheetMetalParameters, '
                f'{_declared(declared[0])} and {_declared(declared[1])}: a '
                f'bent sheet declares at most one, which its folded Shell '
                f'is thickened and unfolded with.')
        cls._bent_sheet_declaration = declared[0] if declared else None

    def render(self):
        """The folded part: the `BuildSheet` builder it was folded in, or
        the folded build123d `Shell`."""
        raise NotImplementedError(
            f"{self.__class__} is a Build123dBentSheetNode and must "
            "implement render(), returning its BuildSheet builder or its "
            "folded Shell")

    def validate(self, rendered):
        """The inherited checks, then the folded sheet's own: its mode, its
        parameters, and that build123d thickens it into one solid and
        unfolds it into one flat, before anything is written."""
        super().validate(rendered)
        self._developed(rendered)

    def shape_from_rendered(self, rendered):
        """The kernel object of the solid this render's sheet was
        thickened into: a rewrap of the derived solid."""
        return self._developed(rendered).solid.wrapped

    def materialize(self, rendered):
        """The `.brep` and `.stl`, then the flat, each only when stale."""
        development = self._developed(rendered)
        super().materialize(rendered)
        flat, = self.kept_artifacts()
        self.publish_artifact(
            flat, lambda temporary: _write_flat(development, temporary))

    def kept_artifacts(self):
        """The flat, `<basepath>.dxf`."""
        return (f'{self.basepath}.dxf',)

    def _developed(self, rendered):
        """This render's development, made once and kept with the render
        result it came from."""
        kept = self.__dict__.get('_bent_sheet_development')
        if kept is None or kept[0] is not rendered:
            kept = (rendered, _develop(self, rendered))
            self._bent_sheet_development = kept
        return kept[1]


##############################################
# The reducer of `Svg` artwork

#: The artwork reducer contract version this module implements. The markings
#: module (`machinome.node.markings`) declares the version it speaks and
#: refuses this module when the two differ (ADR-162's pattern).
SVG_REDUCER_CONTRACT = 1

#: The reduction's one log line keeps the logger it was written under, so a
#: build's log reads as it did before the reducer moved here.
logger = logging.getLogger('node.markings')


def svg_regions(path) -> list:
    """The drawing's CLOSED regions, each one build123d face carrying its
    enclosed regions as holes.

    The file's own origin is kept (`align=None`) rather than moved to the
    drawing's minimum corner, which is what makes a marking's `origin=`
    meaningful and what makes two artworks authored on one sheet register
    with each other. Its Y axis is flipped into model orientation
    (`flip_y=True`, build123d's default), because SVG's Y grows downward and
    the model's does not -- so a drawing authored in a drawing program reads
    the right way up and its faces sit at negative Y.

    Open paths are ignored and COUNTED, in one line at INFO naming the file:
    a drawing's sheet border is an open path that registers the artwork and
    is not part of it -- the Curta's own `results_dial.svg` carries a border
    that measures its roll's unwrapped circumference exactly -- and dropping
    it silently would leave a modeller wondering why the digits do not sit
    where the drawing says. Artwork with no closed region at all is refused:
    a decal with nothing in it is a mistake, not an empty decal.
    """
    import build123d as b3d

    shapes = b3d.import_svg(path, align=None)
    faces = [shape for shape in shapes if isinstance(shape, b3d.Face)]
    ignored = len(shapes) - len(faces)
    logger.info('%s: %d open path(s) ignored, %d closed region(s) read',
                path, ignored, len(faces))
    if not faces:
        raise ValueError(
            f'{path} holds no closed region: a marking is the drawing\'s '
            f'closed regions, and this file has none -- every path in it '
            f'is open. Close the outlines the marking is meant to carry.')
    return faces


def svg_triangles(path, tolerance):
    """The artwork at `path` as flat triangles, unscaled: `(vertices,
    triangles)`, the vertices an `(N, 2)` array of artwork coordinates and
    the triangles an `(M, 3)` array of indices into them.

    Each region is oriented to `+Z` before it is meshed, so the triangles'
    winding is a property of THIS PRODUCER and not of the drawing tool or of
    a transitive dependency's fix-up pass: the markings' placement maths
    maps artwork `+Z` outward by construction -- `Flat` builds its frame so
    `x_axis x y_axis` is the declared normal, and `Wrapped` maps artwork
    `(u, v)` so its tangents' cross product is the outward radial direction
    -- so orienting the artwork here is what makes the built decal face away
    from the part, whichever way the artwork's own regions came out of the
    drawing.

    Each region is then meshed in its own plane through OCCT's incremental
    mesher, which respects the holes the face carries, so a digit's counter
    is a hole in the decal and not a second patch of colour over it. The
    artwork's `scale` is the file's property and is the caller's to apply.
    """
    import build123d as b3d
    import numpy as np

    vertices = []
    triangles = []
    for face in svg_regions(path):
        if face.normal_at().Z < 0:
            face = b3d.Face(face.wrapped.Complemented())
        points, facets = face.tessellate(tolerance)
        offset = len(vertices)
        vertices.extend((point.X, point.Y) for point in points)
        triangles.extend((a + offset, b + offset, c + offset)
                         for a, b, c in facets)
    return (np.array(vertices, dtype=float),
            np.array(triangles, dtype=np.int64))
