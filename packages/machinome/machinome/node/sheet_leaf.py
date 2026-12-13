# Machinome - A framework for mechanical CAD projects
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

from machinome.node.brep_leaf import BrepLeafNode


class SheetLeafNode(BrepLeafNode):
    """Base for the leaf adapters whose part is cut from sheet stock.

    A sheet part is authored as a two-dimensional profile plus a declared
    `thickness`, and its solid is that profile extruded from the XY plane
    along +Z. The extension point is therefore `profile()`, never
    `render()`: `render()` is owned here so that the solid in the tree and
    the cut file on disk cannot describe different parts. A leaf that
    authored the solid separately from the profile would be free to drift,
    and a laser cutter would happily cut the drift.

    The direction matters. Authoring 2D and deriving 3D is a projection --
    one extrusion, no choices. Recovering 2D from an authored solid is an
    inverse problem: which plane to slice on, whether the thickness is even
    constant, how to reconstruct a curve from a slice. So the profile is the
    source and the solid is derived, not the other way round.

    A declared extension point of the `leaf-contract` capability (ADR-163),
    at this one path. A subclass supplies what genuinely differs between
    backends, through four public hooks: how a profile result is reduced
    to its planar faces (`profile_faces`), whether a face lies on the XY
    plane (`lies_on_xy_plane`), how a face is extruded (`extrude`), and how
    a face is written as a cut file to the path it is given (`write_dxf`).
    The *rules* -- one planar face, one part per leaf, on the XY plane, a
    positive thickness -- are here, so every sheet backend rejects the same
    authoring mistakes with the same wording, and so is the DXF's
    publication: the cut file is the one artifact the leaf keeps
    (`kept_artifacts()`), so a build keeps it and a lost one alone is
    written again. A project subclasses a concrete sheet adapter; a sheet
    backend subclasses this.

    Declared members: `profile`, `profile_faces`, `lies_on_xy_plane`,
    `extrude`, `write_dxf`, `thickness`, `validated_profile`, `dxf_file`.

    `dxf_file` is set by the constructor; the others are class members.
    """

    #: Stock thickness, declared per node as a class attribute or passed as
    #: a `thickness=` constructor argument. Passed as an argument it reaches
    #: uniq_id like any other parameter (ADR-026), so two thicknesses of one
    #: panel are two artifacts; declared as a class attribute, a change edits
    #: the source file, which the source-set freshness path already rebuilds
    #: on (ADR-033).
    thickness = None

    def __init__(self, *args, **kwargs):
        # Taken from kwargs rather than captured as a named parameter, so it
        # still travels into AbstractBaseNode's uniq_id: a node keyed
        # without its thickness would serve a 3 mm panel's artifacts for a
        # 6 mm one.
        if 'thickness' in kwargs:
            self.thickness = kwargs['thickness']

        super().__init__(*args, **kwargs)

        # The cut file joins the STL and the BREP in this node's artifact
        # set, under the same basename and the same freshness rules, as
        # the artifact it keeps (`kept_artifacts`).
        self.dxf_file = f'{self.basepath}.dxf'

        # The validated profile of this render, kept because present() needs
        # the very face render() extruded -- deriving the cut file from a
        # second, independent call to profile() is exactly the divergence
        # this class exists to prevent.
        self._profile_face = None

        self._validate_thickness()

    ##############################################
    # The extension point

    def profile(self):
        """The part's 2D profile, in the backend's own terms.

        This is what a sheet part's subclass writes. It must produce one
        planar face -- a single outer boundary with any holes strictly
        inside it -- lying on the XY plane.
        """
        raise NotImplementedError(
            f"{self.__class__} is a sheet leaf and must implement profile(), "
            "returning its 2D cut profile")

    ##############################################
    # The derived solid

    def render(self):
        """The extrusion of the validated profile.

        Not an extension point: overriding it would let the solid and the
        cut file describe different parts.
        """
        return self.extrude(self.validated_profile())

    def validated_profile(self):
        """The one planar face this part's solid and cut file both come
        from, validated once per node."""
        if self._profile_face is None:
            self._profile_face = self._validate_profile(self.profile())
        return self._profile_face

    def _validate_profile(self, profile):
        """Reduce a backend profile result to the single planar face the
        contract demands, naming this node and the offending type when it
        cannot.

        Raised before anything is written: an unmanufacturable profile must
        not leave an artifact behind for a cutter to find.
        """
        faces = self.profile_faces(profile)

        if not faces:
            raise ValueError(
                f"{self.name} is a sheet part and its profile() must produce "
                f"one planar face on the XY plane -- an outer boundary with "
                f"its holes inside -- not {type(profile).__name__}")

        if len(faces) > 1:
            raise ValueError(
                f"{self.name} is a sheet part and one sheet part is one "
                f"piece, but its profile() produced {len(faces)} disjoint "
                f"faces from {type(profile).__name__}; author each piece as "
                f"its own sheet leaf")

        face = faces[0]

        if not self.lies_on_xy_plane(face):
            raise ValueError(
                f"{self.name} is a sheet part and its profile() must lie on "
                f"the XY plane, since the solid is the profile extruded from "
                f"there along +Z by thickness; this "
                f"{type(profile).__name__} does not")

        return face

    def _validate_thickness(self):
        """Fail at construction, not at render: a panel with no declared
        stock is a modelling mistake, and the earliest legible place to say
        so is where the node is written down."""
        if self.thickness is None:
            raise ValueError(
                f"{self.name} is a sheet part and must declare a positive "
                f"thickness, as a class attribute or a thickness= "
                f"constructor argument")

        try:
            thickness = self.as_number(self.thickness)
        except TypeError:
            raise TypeError(
                f"{self.name} is a sheet part and its thickness must be a "
                f"number, not {type(self.thickness).__name__}") from None

        if thickness <= 0:
            raise ValueError(
                f"{self.name} is a sheet part and its thickness must be "
                f"positive, not {thickness}")

    ##############################################
    # The cut file, in the artifact lifecycle

    def kept_artifacts(self):
        """The cut file, `dxf_file`: the artifact this leaf keeps beyond
        its STL and BREP.

        Kept by a build's sweep while the part is in the published tree,
        and, under the B-rep base's rule for kept artifacts, in the leaf's
        currency: the leaf is prepared again while the cut file is missing
        or stale, which writes it again (OpenSpec change
        `keep-the-cut-file`).
        """
        return (self.dxf_file,)

    def materialize(self, rendered):
        """The B-rep adapter's STL and BREP, plus this part's cut file.

        Same guard as the other artifacts: produced only when it is not
        already the file these sources would produce, published through
        `publish_artifact` like any artifact a leaf owns, and the returned
        presentation is the same either way.
        """
        super().materialize(rendered)
        self.publish_artifact(
            self.dxf_file,
            lambda temporary: self.write_dxf(self.validated_profile(),
                                             temporary))

    ##############################################
    # Backend hooks

    def profile_faces(self, profile):
        """The planar faces of a backend profile result, or an empty list
        when it is not a two-dimensional object at all."""
        raise NotImplementedError

    def lies_on_xy_plane(self, face):
        """Whether a validated face lies on the plane the extrusion starts
        from."""
        raise NotImplementedError

    def extrude(self, face):
        """The face extruded along +Z by this node's thickness, in the
        backend's own terms."""
        raise NotImplementedError

    def write_dxf(self, face, path):
        """Write the nominal cut file for a validated face to `path`.

        `path` is a temporary file beside the node's `dxf_file`; the base
        stamps it, records it and puts it in place (`publish_artifact`), so
        the hook writes bytes and nothing else.
        """
        raise NotImplementedError
