=======
History
=======

Unreleased
----------

* **A figure that bends**: ``FigureNode`` and ``Bone``, from
  ``machinome.node.blender``. A person, or another body, stands beside the
  machine as one surface and bends by the bones of a Blender file. Its parts
  are ``BlenderNode``\ s whose objects hang on one armature of one file, and
  ``Bone('upper_arm.L')``, in the class body, is the bone of that name:
  ``bone.rotate(angle, axis)``, in the figure's own ``simulate()``, turns it
  about its head by any value a part's ``rotate`` takes, and the bones
  attached to it follow; ``bone.mesh``, in a test, is the piece of the posed
  body it carries, closed, in world coordinates. A figure is declared,
  placed, coloured, layered and given ports as an assembly is, and is no
  part of the machine: no piece to make, and passed by in the checks over a
  whole machine. It stands as the armature rests, whatever pose the file is
  saved in, and is lit as the file is; a file Blender would bend by another
  rule, a modifier after the Armature or Preserve Volume among them, is
  refused naming the setting. Nothing is added to ``BlenderNode``, and a
  part outside a figure keeps its bytes. Every document is now of version
  18, with a figure's ``bones`` and its parts' ``skin``, which viewer API 38
  reads; a model without a figure publishes the document it did but for that
  number (``pose-a-figure-by-its-bones``, ``draw-a-figure``,
  ``serve-a-figures-parts``, ADR-212).

* **A Blender part's surface, and a coat and a sheen**: a ``BlenderNode``
  part shows the material its object has in the file with nothing written
  in Python: the one material its evaluated slots hold, a Principled BSDF
  of plain values on the Surface of the output Blender's real-time
  renderer takes, its Base Color, Metallic, Roughness, Transmission Weight,
  Coat Weight, Coat Roughness, Sheen Weight, Sheen Roughness and Sheen
  Tint, or a material without nodes, read as a ``SurfaceMaterial`` named as
  in Blender. A ``color`` or a surface written in Python takes its place,
  and a declared ``Material`` lies beneath it; an assembly's look no longer
  reaches a Blender part whose object has a material. What the surface
  cannot carry (the other inputs, one of the nine fed by a node, another
  shader, several materials in the slots, a material Blender could not
  read) is logged as a warning under ``node.blender`` on every build that
  shows the file's surface, and refuses nothing. The reading is kept beside
  the mesh as ``<basepath>.surface.json``, and the node type declares a
  ``source_recipe``, so every Blender part built before is read once more
  on its next build, its STL written again with the same bytes, which needs
  Blender. ``SurfaceMaterial`` takes ``coat_weight``, ``coat_roughness``,
  ``sheen_weight``, ``sheen_roughness`` and ``sheen_tint``, by Blender
  4.0's names, ranges and defaults; ``Material`` takes none of them. A look
  with a coat carries ``coat_weight`` and ``coat_roughness``, and one with
  a sheen ``sheen_weight``, ``sheen_roughness`` and ``sheen_tint``, in a
  document of version 17, which viewer API 36 reads; OpenSCAD draws
  neither; a document without a coat or a sheen keeps its version and its
  bytes (``read-a-blend-parts-surface``, ``draw-a-coat-and-a-sheen``,
  ADR-211).

* **A part's material and surface**: ``Material``, ``SurfaceMaterial`` and
  ``Color``, imported from ``machinome.material``. A part class declares
  one ``Material``, its mass, and one ``SurfaceMaterial``, a coating on it,
  found by their type under names its project chooses, or its surface as
  ``color``; each is described by the parameters of Blender's Principled
  BSDF, ``base_color``, ``metallic``, ``roughness`` and
  ``transmission_weight``, and a ``Material`` keeps its ``name`` and
  ``density_kg_m3``. A part shows its surface over its material, what
  passes through being the product of what each lets through, and ``when``
  chooses between two surfaces by state. A look other than a plain colour
  is published as ``{base_color, metallic, roughness,
  transmission_weight}`` in a document of version 16, which viewer API 35
  reads, drawing glass as plain see-through; OpenSCAD draws its colour and
  an alpha. ``Color('#RRGGBB')`` is a colour: a colour written as a
  string, ``when`` over two strings and the import path
  ``machinome.production.material`` keep working, publish the same
  documents and warn with a ``FutureWarning``, once at each place they are
  written, and a colour string that is not six hexadecimal digits is now
  refused with ``ValueError`` where it is written. Production reads a
  material's name and density, as before (``make-a-part-of-a-material``,
  ``draw-a-part-in-its-material``, ADR-210).

* **A choice by a condition**: ``when(condition, something, otherwise)``,
  imported from ``machinome.math``, three positional parameters, gives
  ``something`` where the condition is not zero and ``otherwise`` where it
  is. A plain-number condition returns the chosen value itself; a symbolic
  one returns a value that chooses when it is evaluated, published as the
  conditional ``(C ? A : B)``, ``C`` a comparison, in a document of
  version 15, which viewer API 34 reads. The two values are two numbers or
  symbolic values, two declared quantities of one dimension, or two
  ``#RRGGBB`` colours; any other pair is refused whatever the condition.
  Only the chosen value counts in the steps of a running or clocked
  simulation, in the browser viewer and in OpenSCAD; called with plain
  numbers, Python computes both values first, as it does where the
  framework poses a model at its drivers' values and builds a simulation at
  its starting state. In a running law, a ``Follow`` envelope or a clocked
  bound a value that itself jumps is refused when the machine is built.
  The refusal of a symbolic ``if`` names ``when``.
  ``machinome.color.color_when``, listed below and never released, is
  deprecated: it warns with a ``FutureWarning`` at its caller's line and
  returns what ``when`` returns, so its models publish the same documents
  (``choose-by-a-condition``, ADR-209).

* **Export one layer of a model**: ``machinome export --layer KEY`` exports the
  parts of one declared layer. The tree is cut (groups left with no part are
  removed, a group whose only child is a group is joined to it with the names
  joined by `` · `` and the operations composed, the root named by the layer's
  label); every driver, state, instruction and event stays; the controls of a
  running document follow the cut tree; only the kept parts' models and pieces
  are written. The document carries a top-level ``layer``, absent from a whole
  export, which is unchanged. An undeclared key, a model with no layer and a
  layer with no part are refused, writing nothing (``export-one-layer``).

* **A part from a Blender file**: ``BlenderNode`` (``machinome.node.blender``,
  installed by ``machinome[blender]``, the new distribution
  ``machinome-node-blender``) is one mesh object of a committed ``.blend``,
  declared with ``blend_source`` and, when the file holds several parts,
  ``blend_object``. Blender, found as ``blender`` on ``PATH``, evaluates the
  object as its viewport does, only when the part is stale, once for all
  the stale parts of a file built together, on one thread and with the
  file's Python disabled; a file carrying Python Blender did
  not run is refused. The part arrives where the object sits, in
  millimetres through the scene's unit scale, and is a mesh with
  ``StlNode``'s ``adjust()`` and watertight gate
  (``wrap-a-blend-part``).

* **A unit is a label**, ``machinome.units.label.Label``:
  ``unit=units.label.Label('digit')`` after ``from machinome import
  units``, on a driver, a state, a port, a joint or a mate's freedom, and
  ``angle_unit=`` and ``length_unit=`` on a ``Free``; text printed beside
  the number and published beside it, never used in a calculation. A
  string is the label's deprecated spelling: it keeps working, reads back
  as the string and publishes the same text, and warns once with a
  ``FutureWarning`` at its own line; it will be refused in the next
  version. A unit of any other type is refused with ``TypeError`` where
  it is declared. ``Free(at=(0, 0, 0), angle_unit=None,
  length_unit=None)``: ``None`` stands for ``'deg'`` and ``'mm'``
  (``write-a-unit-as-a-label``).

* ``machinome.color.color_when`` selects two fixed colors on the same body
  from model state, without changing geometry or part identity. Ordinary
  live publication requires document 14 and viewer API 30; reset, restore
  and replay follow the standing state. This is visual color, without
  emission physics (``color-model-lamps``, ``read-model-color-choice``).

* **A model can carry its own app.** A node class declares its model's
  app with ``App('app/index.tsx')`` from ``machinome.app``, a TypeScript
  or JavaScript file relative to the file that declares it, under any
  attribute name, one per node; only the published root's is read.
  ``machinome build``,
  ``develop`` and ``export`` bundle the root's app through the viewer's
  new seam operation ``bundle`` beside the document, which names it as its
  ``app`` record, and the viewer shows the app in place of its panel. An
  app that cannot be bundled is named in the document and the model still
  published (``build`` exits 0), while an export refuses it and writes
  nothing; ``export --no-widget`` refuses a model with an app.
  ``develop`` follows the app's files: the running build republishes an
  edited app without loading the model again, and every open page is now
  told when a build replaces the document, so it shows each edit, a Python
  edit included, when it is published rather than at the following edit.
  In this release an app is bundled only from a source checkout with the
  viewer's JavaScript dependencies installed. Document versions are
  unchanged; the viewer that shows an app declares viewer API 31
  (``declare-a-models-app``, ``show-a-models-own-app``,
  ``declare-an-app-object``).

* **A model can name layers of its parts.** A project defines each layer
  once, ``Layer('electrical', label='Electrical path')`` from
  ``machinome.layers``, and a node class declares the layers it is on,
  ``layers = ELECTRICAL`` or a tuple of them; ``layers`` is a reserved
  class-body name, checked where the class is written. A subtree is on its
  ancestors' layers, and a child or a subclass adds layers and none removes
  one. Two layers sharing a key in one model are refused when it is
  published. The document carries a top-level ``layers`` list and each
  node's own declared keys, additively, so a model that declares no layer
  publishes the document it published before and document versions are
  unchanged; the viewer that shows a layer declares viewer API 32
  (``declare-a-parts-layers``, ``show-only-a-layer``).

* **``make upload`` uploads one archive per request.** PyPI refused the
  0.9.0 upload part way, at its limit on creating new projects in one
  window and then on the requests themselves, and twine stopped there, the
  archives after it unsent and a rerun stopped at the same place. The
  target now runs ``scripts/upload``: twine once per archive, five seconds
  apart; the folder's ``.uploaded`` remembers what the index holds, never
  requested again; a refused project's other archive is left for later;
  the token is asked once; and the run ends naming the archives PyPI
  refused, for ``make upload`` again later. A direct correction
  (``upload-per-archive``).

* **The B-rep engine and the STEP node run on OCP 8.0 as well.** The
  engine and ``machinome.node.step`` read the collection types and
  downcasts OCP 8 renamed, and a box's limits through OCP 8's own getters
  where its binding cannot return ``Bnd_Box.Get()``, so they import and run
  on OCP 8.0.1.1 as measured in a recorded local environment (cadquery
  2.9.0.dev0, build123d 0.14.0). The declared dependencies are unchanged,
  OCP 7.8 among them, and so is every artifact on it; OCP 8 is not a
  supported or declared dependency. Change ``run-on-ocp-8``.

* **A part folded from sheet stock, experimental.**
  ``Build123dBentSheetNode`` in ``machinome.node.build123d``: ``render()``
  returns build123d's ``BuildSheet`` builder, or the folded ``Shell`` with
  one ``SheetMetalParameters`` declared on the class under any name and
  found by its type; the node thickens the sheet into its solid (``.brep``
  and ``.stl``) and unfolds it into its flat, one DXF 2013 file whose
  layers ``CUT``, ``BEND_UP``, ``BEND_DOWN`` and ``NOTES`` carry the
  outline and holes, the bend centre lines, and each bend's angle and
  inside radius with the thickness and K-factor. A B-rep leaf's kept
  artifacts now join its currency, so the flat is written only when stale
  and a lost one alone comes back, and a kept artifact a B-rep leaf's
  ``materialize`` leaves stale is refused naming it; the flat sheet node's
  cut file is the one other kept artifact of a B-rep leaf. It needs
  build123d 0.14 on OCP 8.0, which Machinome does not declare: elsewhere
  defining one raises ``ImportError`` naming the versions, and continuous
  integration does not fold a sheet. No part has been produced from it and
  no cutting or bending software has read its flat. Change
  ``bend-a-sheet``, ADR-204.

* **A build keeps a sheet part's cut file.** ``machinome build`` removed
  the ``.dxf`` of a ``Build123dSheetNode`` after every build that published
  a new document, a first build or one after a source edit, and wrote it
  again only at the next unchanged build. The cut file is now in the build
  directory after every successful build while the part is in the model,
  and a lost one is written again by the next build without rewriting the
  part's ``.stl`` or ``.brep``. Nothing a project writes changes. Change
  ``keep-the-cut-file``.

* **A part bent from round tube, experimental.** ``Build123dBentTubeNode``
  and ``RoundTube`` in ``machinome.node.build123d``: ``render()`` returns
  ``RoundTube(centreline, outside_diameter=..., wall=...)``, a centreline of
  straight runs and tangent circular arcs drawn with build123d and the
  stock; the node sweeps the annular section along it with build123d's
  ``sweep`` and passes the bent stock through the class's optional
  ``adjust(self, tube)``, which trims and drills it into one solid (the
  ``.brep`` and ``.stl``). It reads the bend table off the centreline's
  lines and arcs, never off what ``adjust()`` returns, into a plain-text
  bend file, ``<basepath>.bend.txt``, its one kept artifact: the stock and
  the cut length, then ``feed``, ``rotation``, ``bend`` and ``radius`` per
  bend and a last ``feed``, nominal, the rotation right-handed about the
  feed. A straight tube is the same node. Refused, naming the node, before
  any file is written: a result that is not a ``RoundTube``, sizes that are
  not positive or a wall not thinner than the outside radius, a centreline
  that is not one open path of lines and tangent arcs, a bend radius not
  larger than the outside radius, a sweep that is not one valid solid, an
  ``adjust()`` that returns anything but one solid. It runs on the declared
  kernel and on build123d 0.14 with OCP 8.0. No bender and no bending
  software has read the file. Change ``bend-a-tube``.

Machinome 0.9.0 (2026-10-31)
----------------------------

**One repository, one release.** The joins of the 0.9 road
(``workflow/ongoing/joins-0.9.md`` and ``workflow/ongoing/release-0.9.md``
at the repository root): the framework, its two engines and nine node
types, the OpenSCAD viewer, and the products that lived in repositories of
their own, the mechanics helpers, the browser viewer, the skills, the films
and the studio, are eighteen distributions of one repository under one
licence, GPL-2.0-or-later or CERN-OHL-S-2.0-or-later at the recipient's
choice, stated once at its root. Every package carries one version, 0.9.0,
declared once in ``.bumpversion.cfg``; ``machinome`` is the one command, to
which the films, the skills and the studio add theirs; the products' pages
are part of the one manual; and one release builds, checks and smokes every
archive into ``dist/v0.9.0``, uploaded in one command. Nothing in the
published document moves: exports declare document versions 1 to 13, and
the matching viewer 0.9.0 reads them with API 29. ADR-182 to ADR-196 are
new. Each item names the archived OpenSpec change that carries its
evidence.

* **The framework is a PACKAGE of its repository.**
  The framework's tree moved, unchanged, under ``packages/machinome/``,
  the directory named as its distribution; the repository root holds the
  licence, stated once and reached from the package by symbolic links,
  the contributor guide, this history, the AI-use statement, the CI, a
  uv workspace with its lock, ``scripts/check-dist`` and the record of
  the campaigns that span packages. The distribution, its import
  package, its command, its extras and the contents of its archives are
  unchanged. Change ``monorepo-layout`` (ADR-182).

* **The B-rep and mesh engines are PACKAGES of their own.**
  ``machinome-engine-brep`` ships ``machinome.engine.brep`` and
  ``machinome-engine-mesh`` ships ``machinome.engine.mesh``, each a
  namespace portion in its own directory under ``packages/``, numbered
  with the framework and pinned to it with ``~=`` both ways; the
  framework's ``brep`` and ``mesh`` extras install them, and the OCCT
  range is stated in the B-rep engine's manifest. Every address, extra
  and install line is unchanged. The version is bumped from the
  repository's ``.bumpversion.cfg``; CI installs the workspace from its
  lock with uv, and ``requirements.txt``, ``requirements_dev.txt`` and
  ``tox.ini`` are retired. Change ``cut-the-engines`` (ADR-183).

* **The CadQuery, build123d, STEP and molejo node types are PACKAGES of
  their own.** ``machinome-node-cadquery``, ``machinome-node-build123d``,
  ``machinome-node-step`` and ``machinome-node-molejo`` each ship
  ``machinome.node.<name>`` as a namespace portion in its own directory
  under ``packages/``, state its kernel and require the B-rep engine;
  ``machinome-node-step`` requires ``machinome-node-cadquery``. The
  framework's ``cadquery``, ``build123d``, ``step`` and ``molejo`` extras
  install them; every address, extra and install line is unchanged. A node
  type whose package is not installed is refused at its import naming the
  extra that installs it, as an absent kernel was. Change
  ``cut-the-brep-nodes`` (ADR-184).

* **The OpenSCAD, SolidPython, JSCAD and STL node types are PACKAGES of
  their own.** ``machinome-node-openscad`` ships the package
  ``machinome.node.openscad`` and the OpenSCAD snapshot renderer, moved from
  ``machinome.viewers.openscad`` to ``machinome.node.openscad.renderer``;
  ``machinome-node-solid2``, ``machinome-node-jscad`` and
  ``machinome-node-stl`` ship ``machinome.node.<name>``, each a namespace
  portion in its own directory under ``packages/``;
  ``machinome-node-solid2`` requires ``machinome-node-openscad``. The
  framework's ``openscad``, ``solid2``, ``jscad`` and ``stl`` extras install
  them, and the framework imports no node type and no engine. A bare
  install carries no node type: a project of ``StlNode`` or ``JScadNode``
  parts names ``machinome[stl]`` or ``machinome[jscad]``, as the refusal at
  its import says. Every other address, every extra and every message is
  unchanged. Change ``cut-the-mesh-nodes`` (ADR-179 and ADR-183 amended).

* **The FreeCAD node type joins the repository.** The native FreeCAD
  assembly adapter, developed in a repository of its own and never
  published, is the extension package ``machinome-node-freecad``, its
  history kept: ``FreeCADAssemblyNode`` and ``FreeCADJoint`` are imported
  from ``machinome.node.freecad`` (formerly ``machinome_freecad``) and
  installed by ``pip install "machinome[freecad]"``, which installs no
  FreeCAD; the runtime, FreeCAD 1.1.4, is found through
  ``MACHINOME_FREECAD_ROOT``. Without the package, its import names that
  line. Its tests join the framework's suite and skip where no runtime is
  set. Change ``join-freecad`` (ADR-185).

* **A node is REBUILT only for edits to what it names in its sources.**
  Editing a definition no node names, in any tracked Python module,
  restamps the node instead of rebuilding it: a cord-tuning edit of a
  wall clock that re-derived 54 rigid parts in 52.4 s re-derives none in
  17.4 s, the parts restamped, against a 15.2 s build with nothing to do.
  A build directory kept from before this change is verified once under
  its own earlier rule and re-recorded; the first edit after upgrading is
  still judged by that earlier rule and rebuilds what it would have, and
  only the edits after it are spared. Change
  ``digest-only-what-the-node-names`` (ADR-186, ADR-071 amended).

* **The mechanics helpers join the repository.** machinome-mechanics,
  published as 0.1.0 from a repository of its own, is the package
  ``machinome-mechanics`` at ``packages/machinome-mechanics/``, its history
  kept: its helpers are imported from ``machinome.mechanics`` (formerly
  ``machinome_mechanics``, which nothing provides any more) and installed
  by ``pip install "machinome[mechanics]"``, with names, signatures and
  formulas unchanged. It keeps its changelog, its specs and its tests in
  its directory, and its manual is part of this one.
  Change ``join-mechanics`` (ADR-187).

* **Packages may add COMMANDS to ``machinome``.** An installed package
  declares a command in the entry-point group ``machinome.commands`` as
  ``name = "package.module:Class"``, its class a command like the
  framework's own: its docstring the help, ``add_arguments`` its options,
  ``handle`` its run, ``needs_node`` declared. ``machinome -h`` lists it
  after the framework's commands and ``machinome <name>`` runs it. A
  framework command's name is never taken, a name two packages declare
  runs neither, and a command that lacks an extra or cannot be loaded is
  listed as unavailable with the reason. Dispatching a framework command
  reads no entry point. The packages that declare one are recorded below.
  Change ``commands-contributed-by-packages`` (ADR-189, ADR-024 and ADR-168
  amended).

* **The browser viewer joins the repository.** machinome-viewer,
  published from a repository of its own, is the package
  ``machinome-viewer`` at ``packages/machinome-viewer/``, its history
  kept: its Python package is ``machinome.viewer.web`` (formerly
  ``machinome_viewer``), run by the framework as ``python -m
  machinome.viewer.web``, and its widget is the first member of the
  repository's npm workspace, installed by one ``npm ci`` at the root. It
  is numbered with the set, pinned ``~=`` both ways by the ``viewer`` and
  ``web-snapshot`` extras, and licensed as every package of the
  repository; it keeps its changelog, specs, decision log and tests in its
  directory, and its manual is part of this one. The framework still finds
  it through the ``machinome.viewer`` entry point and runs it as a
  separate process, and ``machinome vet`` refuses a model that reaches it.
  Change ``join-viewer`` (ADR-188).

* **The machinome skills join the repository, with a command that
  installs them.** machinome-skills, the skills ``machinome`` and
  ``machinome-simulate`` for assistants that read Agent Skills, kept in a
  repository of its own since 20 September 2026, is the package
  ``machinome-skills`` at ``packages/machinome-skills/``, its history kept,
  numbered with the set and installed by ``pip install
  "machinome[skills]"``. Its command, ``machinome skills``, the second a
  package adds to ``machinome``, installs the skills where each assistant
  reads them: ``install`` for the tools named by ``--tools`` (OpenSpec's
  tool ids, and ``agents`` for ``.agents/skills/``) or chosen at a prompt
  that pre-selects the tools found in the project, ``--personal`` for the
  user's own directories, ``update`` and ``list``. A copy carries a marker;
  a skill the command did not write is refused unless ``--force``, and the
  command deletes nothing. The skills are unchanged but for their licence
  field, the set's. Change ``join-skills`` (ADR-190).

* **The videomaker joins the repository, as MACHINOME MOVIE.** The
  videomaker, kept in a repository of its own since 19 September 2026, is
  the package ``machinome-movie`` at ``packages/machinome-movie/``, its
  history kept and its two finished branches beside the line: its Python
  package is ``machinome.movie`` (formerly ``machinome_movie``, which
  nothing provides any more), its Node side lives inside it, and ``pip
  install "machinome[movie]"`` then ``machinome movie setup`` install it.
  Its command, ``machinome movie``, the first a package adds to
  ``machinome``, lists, evaluates and watches a project's movies, and
  checks, voices, previews, renders, builds, serves and reviews a film from
  an episode, a movie document or a project and a movie name, with the
  installed viewer and the user's Node 22. It is numbered with the set,
  licensed as every package of the repository, the second member of the npm
  workspace, and keeps its changelog, specs, decision log and tests in its
  directory; its documents are part of this manual. Change ``join-movie``
  (ADR-191).

* **One command per step.** A ``Makefile`` at the repository root runs the
  repository's steps: ``make sync``, ``make test [PKG=<package>]``,
  ``make lint``, ``make docs``, ``make widget``, ``make check``, and for a
  release ``make bump VERSION=X.Y.Z``, ``make dist`` and ``make upload``;
  ``make`` alone lists them. The set's version is declared once, as
  ``current_version`` of ``.bumpversion.cfg``, and ``make bump`` moves every
  copy and every lock without committing or tagging.
  ``scripts/check-dist --out dist/vX.Y.Z`` keeps the archives it built,
  checked and smoked, the ones ``make upload`` uploads. CI runs the same
  targets; the framework's own ``Makefile`` is gone. Change
  ``release-tooling`` (ADR-192).

* **The studio joins the repository.** Machinome Studio, developed in a
  repository of its own, is the package ``machinome-studio`` at
  ``packages/machinome-studio/``, its history kept: its Python package is
  ``machinome.studio`` (formerly ``floor``) and its command is ``machinome
  studio``, contributed through ``machinome.commands``; the console script
  ``machinome-studio`` is gone. Its frontend is the third member of the
  repository's npm workspace and its wheel carries the built surface, the
  profiles and the skills, ``machinome-simulate`` linked from the skills
  package. It is numbered with the set, installed by ``machinome[studio]``,
  licensed as every package of the repository, keeps its changelog,
  specs, decision log and tests in its directory, and its manual is part
  of this one; ``machinome vet`` refuses a model that reaches it. Its test
  tool and its skills take the engines' and the node package's 0.8
  spellings. Change ``join-studio`` (ADR-193).

* **Viewers are PROVIDERS behind one seam, chosen by name.** The core
  declares the contract of viewers in ``machinome.viewer``: a contract
  version, the operations a viewer may offer (``present``, ``capture``,
  ``serve``, ``embed``), and the refusals of an absent viewer by its extra,
  an unknown name, a viewer of another contract and an operation a viewer
  lacks; nothing is substituted. The web viewer is the provider
  ``machinome.viewer.web`` of ``machinome-viewer``, which serves and
  captures in the framework's own process: a rebuild reaches the open page
  as a message on its socket, without a reconnect. The OpenSCAD viewer is
  ``machinome.viewer.openscad``, the distribution
  ``machinome-viewer-openscad``, installed by ``viewer-openscad`` and by the
  ``openscad`` and ``solid2`` extras. ``machinome snapshot``, ``develop``
  and ``export`` take ``--viewer <name>``, else the project's ``viewer``
  under ``[tool.machinome]``, else their default; ``--renderer`` is refused
  naming ``--viewer``. The entry point ``machinome.viewer``, the core's
  ``machinome.viewers``, the table's renderer column and every run of
  ``python -m machinome.viewer.web`` by the framework are gone, and
  ``machinome vet`` refuses a model that reaches the seam. Change
  ``viewer-seam`` (ADR-194).

* **The viewer's verbs are the framework's** ``viewer`` **command.**
  ``machinome viewer describe``, ``serve`` and ``capture`` dispatch through
  the seam to the viewer ``--viewer`` names, else ``web``, reading no
  project manifest, each asking the operation it needs (``embed``,
  ``serve``, ``capture`` of a published document) and refusing by name a
  viewer that lacks it; ``machinome viewer`` with no verb prints the same
  report, byte for byte. The seam's capture request names its camera by the
  notation or by its parts (``eye``, ``target``, ``up``, ``fov``), never
  both. The console script ``machinome-viewer`` is removed with no alias,
  serve's three ignored frontend flags with it, and ``python -m
  machinome.viewer.web`` runs ``machinome viewer``. The web viewer's
  session prints ``Serving at http://0.0.0.0:PORT (Ctrl+C to stop)`` once it
  listens, the address uvicorn no longer announces on a socket it is
  handed. Change ``viewer-command`` (ADR-196; ADR-188 and ADR-194
  amended).

* **Every page of the manual says what it needs.** A page begins with
  ``.. needs::`` and the extras a reader installs to follow it, or
  ``none``; the manual's own Sphinx extension, ``docs/_ext/manual_extras.py``,
  shows them at the top of the page with what they need outside pip, and
  the installation page lists every extra of the manifest with the pages
  that need it. The build refuses an undeclared page and a table of
  extras that is not the manifest's. The tutorial's install line names
  ``build123d``, which its digits need. Change ``manual-extras``
  (ADR-195).

* **The mechanics helpers are NUMBERED WITH THE SET.**
  ``machinome-mechanics`` leaves the number of its own it kept at its join:
  the root's ``.bumpversion.cfg`` moves its version with every package's,
  its requirement on the framework and the ``mechanics`` extra are ``~=``
  pins both ways, and the manual states its version as the framework's.
  Its 0.1.0 stays the release it was. Change ``release-0-9-0`` (ADR-187
  amended).

* **CI pins a full release of the uv action.** The workflow named
  ``astral-sh/setup-uv@v10``, a floating major tag the action keeps for
  no release past v7, so every job of the monorepo's first run on GitHub
  failed at setup and a release tag would have created no GitHub
  release. Each job names ``astral-sh/setup-uv@v10.3.2``, the same
  release in every job, held by a test. A direct correction
  (``pin-setup-uv``).

* **CI's browser snapshot job names the test where it is.** The job ran
  ``tests/test_browser_renderer.py::BrowserSnapshotEndToEndTest``, the
  module ``viewer-seam`` renamed to ``tests/test_web_viewer_capture.py``,
  so the job collected nothing and failed; it names the module the class
  is in, held by a test that the step's module and class exist. A direct
  correction (``browser-snapshot-path``).

* **The studio's session-opening fixture carries a git identity.** Creating
  a project commits its scaffold with the environment's git identity, which
  a CI runner has none of, so the one test that creates a project through
  the registry failed there with git's "Author identity unknown" while
  passing on a maker's machine; the fixture gives the identity the floor
  and project-open fixtures already give. A direct correction
  (``creation-test-identity``).

Machinome 0.8.1 (2026-10-10)
----------------------------

**Corrections from real machines.** The fix-warts-3 campaign
(``workflow/ongoing/fix-warts-3.md``) and four cycles from testing a wall
clock and a combination lock, all landed after the 0.8.0 tag and released
as a patch: nothing is added to the vocabulary, the published document
(versions 1 to 13) and the viewer API (29) do not move, and the matching
viewer 0.8.1 is 0.8.0 renumbered. No ADR is new; ADR-033, ADR-096 and
ADR-142 are amended. Each item names the archived OpenSpec change that
carries its evidence.

* **The exact checks are FAST where parts touch.** A wall clock's weight
  shell against its screw took 324 s to confirm an empty common; the
  witness now reads a point's side from each part's nearest boundary
  before a slow classifier, and takes half a second. Distances run on
  every core (a lock's 730 pairs, 186 s to 33 s). An inside-out operand
  is refused by name, and a lone inside reading its neighbourhood
  contradicts no longer refuses an empty common (ADR-142 amended).
  Changes ``witness-on-a-touching-pair``,
  ``distance-asks-the-kernel-threaded``,
  ``an-inside-out-operand-is-refused-by-name``,
  ``a-witness-is-interior-in-its-neighbourhood``.
* **A build SETTLES and FOLLOWS its sources.** A fresh checkout's build
  no longer restarts without end on a mesh newer than its module; an edit
  behind a library's ``__init__.py`` rebuilds what imports through it
  (ADR-033 amended); a production reads a built model once; a snapshot
  leaves a SCAD-authored part's own ``.scad`` as the build wrote it.
  Changes ``build-settles-on-a-grown-source-set``,
  ``follow-a-sibling-packages-init``, ``production-reads-once``,
  ``release-metadata-and-vestiges``.
* **A refusal NAMES what it refused.** The joint's own kind, the mate that
  states a range, a self-driven coordinate at class definition, a read of
  ``children`` before linking, an undeclared leaf source by class and
  attribute; a failing assertion names parts by path, and a failing test
  its first failing instant, with a set-up that raises reported as an
  error. Changes ``name-what-is-refused``, ``children-refuse-early-reads``,
  ``refuse-the-undeclared-file-by-name``, ``name-solids-by-path``,
  ``report-the-instant``.
* **Corrections.** A near-axis direction snaps only as a whole and stays
  unit; a repeated copy reads its index while constructed (ADR-096
  amended); a clocked snapshot restores only into its own machine; a
  reused ``Follow`` prefix carries its paths; a production's reports are
  judged in their scope; bodies are counted without a repair that needed
  networkx; the running corpus keeps a stop made after a restore;
  ``snapshot --preview`` and negative camera vectors work again. Changes
  ``snap-keeps-the-triad-unit``, ``resolve-repeated-joints-per-copy``,
  ``clocked-snapshot-identity``, ``snapshot-the-follow-prefix``,
  ``production-reports-in-scope``, ``count-bodies-without-repair``,
  ``keep-the-corpus-cursor-honest``, ``tooling-paths-and-flags``.
* **The viewer extra installs the MATCHING viewer.** ``viewer`` and
  ``web-snapshot`` require ``machinome-viewer>=0.8.1``. Changes
  ``viewer-extra-floors-at-the-matching-viewer``,
  ``the-identity-test-reads-the-viewer-extras-name``.
* **The manual and README.** The README describes the package; the
  manual's strict build is a gate. Changes ``readme-for-readers``,
  ``strict-manual-build``.

Machinome 0.8.0 (2026-10-05)
----------------------------

**A lean core.** The first layer of the lean-core campaign
(``workflow/ongoing/lean-core.md``): the architecture of the package split
built inside one repository and one distribution, before any package is
cut. A bare install is the core alone, every name has one address, the two
comparison engines are named for what they consume, and OpenSCAD is one
node family among the others. From this release Machinome is licensed
GPL-2.0-or-later or CERN-OHL-S-2.0-or-later, at the recipient's choice.
Nothing in the published document moves: exports declare document versions
1 to 13. Each item names the archived OpenSpec change that carries its
evidence.

* **A decided verdict OUTLIVES the run (ADR-156).** A 3D-printed wall
  clock's 22 tests took 1255.9 s in every fresh process because each run
  recomputed the same booleans; verdicts are kept under the build root,
  keyed on the state of the parts, and the next run takes 27.8 s with the
  same results. Change ``persistent-verdict-memo``.
* **An export RECORDS the revision it was made from (ADR-158).** A film of
  a mechanical calculator is held to the model it shows; the manifest
  gains an additive ``source`` record. Change
  ``export-records-its-revision``.
* **A clocked simulation NAMES its machine.** The same film's take read
  the clocked identity from a private attribute; ``sim.identity`` is
  public. Change ``sim-identity``; no ADR.
* **A project reached through a symbolic link BUILDS in its own build
  root.** The same calculator, reached through a linked directory, built
  outside its build root; a node's source is a resolved path. Change
  ``sim-through-a-symlink``; no ADR.
* **The B-rep engine's currency is the KERNEL'S OWN SHAPE, and the core
  holds no kernel code (ADR-160, ADR-161, ADR-162).** A B-rep leaf written
  outside machinome, reading FreeCAD's files, imported CadQuery only to
  cast its shape; the engine works on OCCT alone behind a versioned seam,
  and ``machinome.exact`` goes. Change ``exact-engine``.
* **The leaf bases are a DECLARED, VERSIONED contract (ADR-163, ADR-164,
  ADR-165).** The same leaf evicted a private cache and overrode the
  core's private currency; ``publish_artifact``, ``source_recipe``, the
  observation-keyed shape cache and ``leaf_contract`` replace every reach.
  Change ``leaf-contract``.
* **The core recognises NO node type by its class name (ADR-166).** A
  leaf outside the core was described as its own "backend"; the refusal
  names the node and its class. Change ``backend-switch``.
* **A kernel is an EXTRA, and each leaf type one module under the node
  package (ADR-167, ADR-168, ADR-169).** A project on one
  front end installed two it never used, about 5.5 s of import cost, and
  the pinned pair blocked both upgrades; the adapters package is
  dissolved. Change ``lean-install``.
* **The core's symbolic value is its OWN TYPE (ADR-170, ADR-171).** Five
  core modules imported SolidPython for an expression and nothing else.
  Change ``expression-type``.
* **SCAD is a PRESENTATION the core describes, written only where it is
  read (ADR-172, ADR-173).** A build no longer writes the ``.scad`` of an
  assembly, a fusion or a flexible part. Change ``scad-presentation``.
* **Production is an INDEPENDENT, nested, lazy asset over a read-only model
  (ADR-174, ADR-175).** A mechanical calculator's printed and bought parts
  come from one STEP file, and its author's bill of materials states
  quantities, infill and finishing geometry cannot. Change
  ``production-layer``.
* **The mesh engine is a PROVIDER installed by an extra (ADR-176).** The
  core called manifold3d's API from the test framework and fusion; it now
  asks the engine. Change ``mesh-engine``.
* **The OpenSCAD family is a NODE PACKAGE, and the core names no technology
  (ADR-177, ADR-178, ADR-179).** Two earlier cycles had put SCAD writing
  behind a seam while fifteen core modules still presented, named and
  swept SCAD; an acceptance scan finds ``scad`` only in the family. Change
  ``openscad-out``.
* **The engines are named for the REPRESENTATION each consumes (ADR-180).**
  ``brep`` and ``mesh`` replace a claim ("exact") and a quality
  ("faceted") in every address, flag, extra and value. Change
  ``brep-mesh``.
* **The node package's root EXPORTS NOTHING (ADR-181).** Every name is
  imported from its module; the root refuses each of its former twenty-one
  names naming the line to write. Change ``root-cleanup``.
* **The release is RECORDED.** Change ``release-0-8-0``.

Machinome 0.7.1 (2026-09-27)
----------------------------

**Parts placed by relation.** Frames and mates, ``machinome vet`` and
three corrections, all landed after the 0.7.0 tag and released as a
patch: the published document, the viewer API (27) and the document
versions (1–13) do not move, and the matching viewer 0.7.1 is 0.7.0
renumbered. Each item names the archived OpenSpec change that carries
its evidence.

* **A mate COMPILES to a rest placement, a joint and a coordinate
  (ADR-147).** A robot arm's five-link root chain stated every pin
  twice, a placement in the parent's ``render()`` and a joint in the
  child, agreeing only through shared constants; its design already
  carried the connectors. ``Frame(at=, z=, x=)`` declares a connector
  in a part's own rest frame and ``elbow = forearm.hinge.on(elbow_pin,
  Revolute(...))`` in the assembly compiles, at realization, to the
  rotation and translation that put frame onto frame, a ``Revolute`` on
  the child about the moving frame's ``z``, and a coordinate on the
  assembly. Change ``place-parts-by-mate``.
* **A mate's freedom may STATE ITS OWN LINE (ADR-148).** The same arm's
  connectors were attachment frames whose ``z`` lay across the joint
  line for two of five links. ``Revolute(axis=, at=)`` as a mate's
  freedom, read in the moving child's frame, fixes the line; the frames
  still fix the rest. Change ``state-the-mate-line``.
* **Frames and mates READ BACK.** ``resolved_frames(node)`` and the
  documented ``Mate.moving``, ``fixed`` and ``freedom`` let the arm's
  tests hold its connectors to its design without re-deriving the
  default-``x`` rule. Change ``read-frames-and-mates``; no ADR.
* **A mate's freedom may be a FUNCTION of the assembly (ADR-150).** A
  two-armed robot mirrored side to side states a different axis and
  range per side; ``axis`` and ``range`` may each be one function
  called once with the realized assembly. Change
  ``state-the-freedom-per-instance``.
* **A mate's freedom may be a PRISMATIC (ADR-151).** A four-joint arm's
  gripper fingers are prismatic in their design; ``Prismatic`` as a
  freedom slides the part, the coordinate a length in ``'mm'``. Change
  ``slide-by-mate``.
* **A mate may LEAVE ITS FREEDOM OUT (ADR-152).** A quadruped's
  forty-eight bought parts sit connector onto connector on the parts
  that hold them; ``servo.ears.on(servo_seat)`` places and compiles to
  nothing else. Change ``hold-by-mate``.
* **Mate mechanical contracts RESOLVE the generated child joint
  (ADR-153).** A calculator's crank carries a pawl-dependent ``Bound``,
  additive stops and a selected ``Turn``; a moving mate accepts them
  through its generated joint with one bank coordinate. Change
  ``mates-in-mechanical-contracts``.
* **A mate may REFERENCE an existing child joint (ADR-154).** The
  calculator's seventeen register dials keep their ``turn`` coordinates
  under ``ones.axle.on(ones_seat, ones.turn)``: the frames place, the
  joint stays. Change ``mate-existing-child-joint``.
* **Explicit frame directions RETAIN precision.** A frame given both
  ``x`` and ``z`` keeps its normalized basis unsnapped, the one its
  mates compose; the omitted-direction path is unchanged. Change
  ``explicit-frame-direction-precision``; no ADR.
* **vet CHECKS a project against a versioned universe (ADR-149).** A
  site's intake, the studio floor and a browser runtime run projects
  they did not write; ``machinome vet`` judges the project's bytes
  against the universe declaration shipped with the package, the
  framework, the kernels and the pure stdlib tier, and the source
  adapters refuse a source outside the project. Change
  ``vet-the-project``.
* **External wrapper identity INCLUDES its defining source (ADR-155).**
  Two same-named wrappers of one STEP in two modules of one project
  invalidated each other's artifact until a faceted build did not
  terminate; the built-in source-bound adapters qualify their identity
  with the defining source relative to the project. Change
  ``external-wrapper-cache-identity``.
* **A mate's rest rotation is RECOVERED stably.** Matrix-to-axis-angle
  recovery amplified cancellation residue into phantom axis components
  after a pure principal turn; the recovery is stabilized with the
  ``1e-9`` snap, order and identity omission unchanged. Change
  ``stable-mate-rotation-conversion``; no ADR.
* **The vet fixtures are COMMITTED.** Eleven ``test_vet_*`` tests were
  red in the suite and in CI since ``vet-the-project``: ``.gitignore``
  ignores ``parts/``, which hid the three fixture packages
  ``tests/vet_projects/*/sim/parts/`` from that cycle's commit. The
  rule gains a negation for the fixtures. Change ``release-0-7-1``.

Machinome 0.7.0 (2026-09-23)
----------------------------

**Source code for machines.** Machinome continues solid-node 0.6.0 with
the same Git history, under the ``machinome`` GitHub organisation.
The rename avoids confusion with Tim Berners-Lee's Solid project.
The distribution, import package and command are now ``machinome``;
project tables use ``[tool.machinome]`` and former ``SOLID_NODE_*``
settings use ``MACHINOME_*``. No former import or command alias is shipped.

This release describes a machine's parts, shared dimensions, movement,
inputs and stored state together. Its user-facing summary and migration
map are in ``docs/changelog.rst``, ``docs/releases/release-0.7.rst`` and
``docs/upgrading.rst``. The complete engineering record is preserved in
``docs/releases/development-0.7.rst``.

Release preparation completes the independent mechanics extraction:
``machinome[mechanics]`` installs ``machinome-mechanics`` 0.1.0 and
projects import its twelve helpers from ``machinome_mechanics``.
Viewer 0.7.0 reports API 27 and reads schemas 1–13, including running
``Play`` clearance pickup, explicit time drives, source-timed motion,
the two-surface ``Follow``, finite profile contact and two ``Turn``
controls on one visible part that select different declared joints.
Fresh installations bound ``ocp-gordon`` below 0.3 to preserve the
shared OCP 7.8 CAD runtime.

* **A retained coordinate FOLLOWS two certified clearance surfaces
  (ADR-141).** The Curta Type I's radial positioning ball is free
  between a bell surface and an independently moving carriage collar:
  a self-read switch law pushed it outward but pulled it back when the
  bell retreated, and ``Play`` has one source and fixed offsets. Under
  a running root ``Follow(lower=, upper=)`` projects one banked scalar
  coordinate through the two authored surfaces, ``max(lower,
  min(retained, upper))``, at every certified affine piece of the tick,
  visiting both one-sided closures and the exact value at each cut and
  never snapping a numeric seam by a tolerance. The lower and upper
  dynamic ``Bound`` relations on that coordinate must structurally
  match the two surface graphs; they locate the first admissible
  contact from their original samples plus the certified cuts and
  cut-side candidates, and a strictly positive closure with no
  representable positive neighbour refuses the tick rather than passing
  an undetectable contact. Sources are inputs, held bank values or
  unbranched ordinary affine chains carried as exact ``Motion.line``
  paths; other ancestry is refused rather than approximated by a chord,
  and the follower is terminal among program edges. The producer
  publishes a ``kind: "follow"`` edge with both graphs and nullable
  jump plans, and only a document carrying one declares **version 12**;
  the viewer's API 25 reads it. Change
  ``follow-two-clearance-surfaces``; ratified by the pilot's decision
  to release 0.7.0 with it.
* **An inherited control FOLLOWS a compatible child replacement
  (ADR-146).** The Curta Type I's ``LoopOperatingTrial`` replaces its
  inherited ``carriage`` with a specialized subclass and declares
  ``controls = {**OperatingCurta.controls, 'deploy loop': Turn(...)}``,
  keeping 25 hand controls and adding one. Class definition refused
  ``shift carriage`` because the copied control still referred to the
  ancestor's ``carriage`` declaration, not to the child at that path.
  A control that is the same object under the same name in an ancestor's
  validated table, whose first named child the subclass replaces at the
  same path with a subclass-compatible declaration, now resolves its
  part and selected joint on the effective tree at compilation, where
  the existing ownership, ancestry, banked-coordinate, domain, driver
  and input-reachability checks still decide it. Every other control
  still requires exact declaration identity: a new control borrowing an
  ancestor's or a foreign same-name child, an incompatible replacement
  and a missing nested path refuse by control name, and an explicit
  ``controls`` table remains a replacement, never a merge. No syntax, no
  document field (still **version 13**) and no producer wire change;
  the trial's second ``Turn`` on the clearing ring's leaf is read by the
  viewer's API 27. Amends ADR-117 for this case only. Change
  ``inherit-controls-through-replaced-child``; ratified by the pilot's
  decision to release 0.7.0 with it.
* **A running move LANDS where it was sent, and a broken law REFUSES.**
  The Curta Type I's installed reverser trial reported a zero-duration
  ``move(to=3.9075)`` blocked at a bound equal to its target: the
  request's travel rounded and ``current + travel`` landed one binary64
  step past the stated endpoint. A ``move(to=...)`` now keeps its
  converted native endpoint apart from its travel and commits that
  endpoint at its terminal admission, judging the bounds against the
  state that is committed; relative moves, rates, intermediate samples
  and genuine stops are unchanged. On the same machine a square-root
  law taken outside its domain raised ``math domain error`` while the
  failed command stayed active, and a finite-input product could bank
  infinity: both now become the existing ``UnsupportedLaw`` refusal of
  the tick, with bank, tick, records and pose left as before it and
  earlier successful ticks preserved. Changes
  ``exact-absolute-bound-landing`` and
  ``refuse-running-domain-law-error``; the viewer's
  ``running-target-endpoint`` and ``refuse-nonfinite-running-law-start``
  are the paired reader corrections.
* **A finite profile contact is a term in a running Bound (ADR-144).**
  The Curta Type I reverser trial selects its axial stopping planes with
  numeric running Bounds but lacked the angular input: whether the
  pinion's and drum's finite planar covers touch. Expanding every convex
  polygon pair into scalar expression nodes would have needed 633,552
  pairs for one pinion against a nine-tooth drum. An immutable
  ``ConvexProfile`` now holds independently authored finite convex CCW
  loops, validated exactly and never repaired, and ``profile_overlap``
  places two of them in rigid XY and returns positive 1.0 on inclusive
  AABB/SAT contact, otherwise positive 0.0. A symbolic call is admitted
  only as a term in a running Bound's absolute limit expression, whose
  64-sample/bisection search, held-own rule and attribution are
  unchanged; other symbolic uses refuse it by name. The program
  deduplicates the profile data and only a document using it declares
  **version 13**, publishing ``program.profiles`` once with small
  ``profileOverlap(...)`` calls in the bound expressions; full profile
  content joins the program identity, and the viewer's API 26 reads it.
  One integration attempt may reuse successful placements and pair
  decisions in private 256-placement/1,024-pair scopes, and
  ``index-placed-profile-aabbs`` lets repeated large contacts prune
  provably disjoint polygon pairs through a per-attempt AABB tree
  (1.00–1.64 CPU seconds saved on the reverser tick). The predicate is
  pointwise, not continuous collision detection, and proves no installed
  geometry cover. Change ``convex-profile-contact-predicate``; ratified
  by the pilot's decision to release 0.7.0 with it.
* **Running bounds reuse what they already proved (ADR-139, ADR-140).**
  At the viewer's default cadence the Curta's crank Bound eagerly bound 126,032
  expression nodes each tick while 1,479 depended on the moving bell.
  A ``Run`` now keeps one successful standing-bind snapshot per
  compiled constraint and reuses it when the graph, the moving-name set
  and every referenced standing input are bit-identical finite numbers;
  a path keeps its own last successful first-point bind on the same
  terms. Two later cycles share a successful ``Follow`` prefix
  propagation between the bounds that replay it at the same fraction
  within one stretch (``cache-follow-prefix-probes``) and reuse
  identical successful law folds within one tick
  (``cache-folded-law-graphs``). Every cycle was accepted only on
  bit-identical ordered bound samples and banks; laws, tolerances,
  timestep and sample counts are unchanged, and the machine is still
  not interactive. ``streamline-graph-numeric-evaluation`` then stopped
  the numeric graph evaluator building child-argument lists for scalar
  leaves and binary operations, with identical ordered results and bank
  (a median 4% of the reverser trial's tick).
* **An exact comparison FAILS CLOSED (ADR-142, ADR-143).** The Curta's
  positioning sphere, shifted 0.2 mm into its frame, shares positive
  interior with it, and OCCT's common returned a valid empty shape. After
  an empty exact common the kernel now sections the pair and classifies
  candidate points against each solid at zero tolerance; a point
  strictly inside both, farther from every face than that face's own
  native tolerance, raises ``ExactCommonInconsistency`` rather than
  passing as clearance, and a check that cannot complete raises
  ``ExactCommonVerificationError``. The reverser-tooth survey then
  showed OCCT's destructive Common altering a reused drum's tolerances
  until its fortieth comparison was grossly wrong: native Common, Fuse
  and the witness Section now receive private copies of both operands.
  ``intersect_shapes`` and the exact assertions share the rules; no
  mesh verdict, overlap epsilon or universal Boolean repair is claimed.

* **A determined source RETAINS its motion path (ADR-137, ADR-138).**
  The Curta's unchanged crank request carried correctly with six result
  stations and lost the carry with seven and eleven: the traced executor
  handed each downstream block only its predecessor's net increment, a
  chord that replaced a stroke and dwell with a ramp and re-timed the
  earlier gate. Demanded, propagation-local motion paths are now composed
  over the common request fraction; a source is commanded, held or
  determined and its path is restricted, never replaced by a chord.
  Range location and contact probes read the same paths as commits.
  Because an endpoint-era viewer reads the corrected payload and silently
  executes the wrong carry, every newly exported running program declares
  document version 11 and its identity carries ``source-timing
  version=11``; the paired viewer declares API 24. Change
  ``preserve-carry-across-graph-expansion``.
* **Running evaluation on a calculator-sized graph.** Nine measured
  cycles on the frozen Curta runtime graph, each accepted only on
  bit-identical bank parity: ``memoise-declared-ports``,
  ``memoise-expression-order``, ``reuse-path-order``,
  ``numeric-path-calls``, ``compile-graph-evaluation``,
  ``compile-moving-path-evaluation``, ``compile-path-operations``,
  ``evaluate-traced-constraint-path`` and ``demand-bound-read-paths``.
  An ordinary two-second crank turn fell from 72.56 to 27.87 CPU
  seconds. ``exact-leaf-shape-currency`` separately makes an exact leaf
  recover native geometry from a stale BREP after its SCAD presentation
  has been assembled.

* **A clocked stroke can be WATCHED: an instruction is one request.** A
  clocked machine could compute a whole stroke exactly and could not show
  it happening. The originating project is
  ``projects/Calculators/Curta-Type-I-3x``, whose ``ClockedCurta``
  declares ``'Turn crank': Instruction(by={'crank_rotation': 360},
  duration=2)`` and got nothing for it: the table was published with no
  meaning, ``trigger`` was refused BY NAME under a clocked root, and the
  only way to turn the crank was one ``move`` that jumped a whole
  revolution and posed the tree once at the end. Under a clocked root an
  instruction is now ONE REQUEST and nothing else — ``by={id: travel}``
  is ``move(id, by=travel)``, ``targets={id: value}`` is ``move(id,
  to=value)``, through the same resolution every other base uses — and
  ``trigger`` RETURNS that request, so a caller that pressed a button
  holds exactly what a caller that moved the input holds. Such an
  instruction names EXACTLY ONE driver: a request names exactly one
  moving input, so an instruction naming two would be a SEQUENCE, which
  is a program, and one naming none would move nothing; both are refused
  where the machine is COMPILED, which is before any document exists, so
  every instruction a version 8 document carries is one a consumer can
  PLAY. The declared ``duration`` is carried and means NOTHING to the
  machine — a request is a path, not an interval — and says how long a
  CONSUMER draws the transition. A request now reports BOTH ENDS of the
  path it travelled, ``origin`` and ``end``, taken verbatim from the bank
  and so in the input's NATIVE units, the units every commit's ``value``
  speaks: a drawer walks the moved input between them, applies every
  commit already reached and poses from the bank, one solve and N poses,
  with no machine work in the frame loop. The same project measured the
  alternative and ruled it out: one stroke costs 0.07875 s in Python and
  36.95 ms in Chromium, and the same stroke sliced into twenty
  requests costs 1.56363 s and 647.7 ms. The DOCUMENT does not change:
  no field, no key, no version bump, no producer change, and a version 8
  document published after an instruction has a meaning is byte for byte
  the one the same root published before it had one. The clocked
  conformance corpus records a ``trigger`` step in each instruction form,
  and both ends of every path, so the two runtimes are pinned to what a
  BUTTON does and not merely to what a hand-made request does.

* **A clocked machine publishes what it IS: document version 8.** A
  machine with MEMORY could be built, tested and photographed, and could
  not leave the process: every document producer refused a tree that
  declared a ``State``, because a clocked pose reads its states as FREE
  NAMES and a consumer that believed it could read the document would
  resolve them to nothing. Such a tree now publishes **version 8**, a
  rung read off the ROOT'S DECLARATION and DOMINATING every other, with a
  top-level ``clocked`` object carrying the machine compile time decided:
  every committing relation as its sources in written order, its ``at``
  as ONE jump node and its level, one law expression per target and the
  structural SHAPE of every input that can move that level; every
  compiled constraint as its chain, its bound read under a minted
  own-name, its jump plan and its per-input shapes, with the level left
  as the consumer's own subtraction; the banked clock as the free name
  ``time`` under ``Time.elapsed()`` and ``null`` otherwise; an
  ``identity`` digest, so a bank taken against one machine is refused
  against another; and the two ``limits`` a clocked path reaches.
  ``states`` joins ``drivers`` as a SECOND table, because every key of
  ``drivers`` is a handle a person may move and no key of ``states``
  ever is, and there is no ``coordinates`` table, because a clocked bank
  holds no joint coordinate and every number in it is already published.
  A ``%`` in a published commit LAW is desugared to Python's floored
  remainder, since the executor CALLS the project's callable rather than
  evaluating the graph, while a chain, a bound and a constraint level
  keep the document's truncated ``%``, which is what the framework
  evaluates them by. A commit that computes an INFINITY or a NaN refuses
  its whole request, naming the relation, the state and the value: that is
  the rule the document states for a consumer, and the framework keeps it
  on its own side too. Every declared ``Instruction`` is published in the
  version 5 shape and given no runtime meaning; a control stays refused.
  A build and an export WARN and publish where the installed viewer
  cannot read version 8; ``solid snapshot --renderer web`` is refused
  before the browser starts, writing no image and leaving no staging
  directory; the OpenSCAD renderer, ``render()``, ``assemble()``,
  ``build_stls()`` and ``solid test`` are untouched. The two runtimes now
  share a clocked conformance corpus that is **exact, bit for bit** —
  thirty machines, eighty-one steps, no tolerance window anywhere — with
  its basis stated operation by operation and a coverage inventory the
  generator refuses to write below. A tree that declares no ``State``
  pays nothing and publishes a byte-identical document, and versions 5,
  6 and 7, the running corpus and ``Time.running()`` are untouched.
  Two landings the shared solver had no answer for were closed with it:
  a crossing belongs to the request whose path CONTAINS its landing — so
  a request ending exactly on a STRICT surface leaves it for the request
  that begins there, which fires it, and a ``sign`` level moved off zero
  now takes both of its rising steps — and the landing walk sizes its
  first step by the SEGMENT it walks, so a bank standing outside a bound
  with its coordinate at exactly zero reports its stop instead of
  raising.

* **A clock without a run: ``Time.elapsed()``, and an event on it.** A
  machine that is OPERATED has elapsed seconds; a machine on a timeline
  has a loop. Until now "elapsed seconds that never wrap" could be said
  only as half of ``Time.running()``, whose other half retains every
  coordinate and integrates every law at a fixed cadence — the
  generality the clocked discipline exists not to pay for. ``time =
  Time.elapsed()`` is now a THIRD spelling of the time base, declared by
  the same rules as the other two, and the time base and the state
  discipline are INDEPENDENT: only a declared ``State`` makes a model
  clocked. A root declaring ``Time.elapsed()`` and no state is admitted
  and equivalent — the same stepped simulation, the same reads, and a
  document byte-identical to an undeclared root's — and what the base
  adds is a MEANING for ``time``. Under a CLOCKED root it adds a banked
  clock: ``time`` in the bank in seconds, initial ``0.0``, opened by
  ``Sim(model, state={'time': ...})``, returned by ``sim.state``, read by
  ``sim.time`` (the one refused name a declared elapsed base gives back),
  carried by ``snapshot()``/``restore()`` and zeroed by ``reset()``. The
  SAME verb moves it — ``sim.move('time', by=)`` or ``to=``, in seconds,
  with every driver standing, or one driver with the clock standing —
  and elapsed seconds never reverse, so a request that would run the
  clock BACKWARDS is refused by name while zero is admitted, firing
  nothing and posing what already stands. ``time`` is a SOURCE of a
  committing relation exactly as a driver is: ``(time & engaged &
  count).commits(count, at=release, law=advance)``, every RISING step of
  ``at`` along the request's path one event located EXACTLY, ordered by
  path, read pre-event and synchronously, with ties by identity of the
  landing float. A pendulum's release is AFFINE in time, so it is solved
  by one division and **no tolerance is introduced anywhere**; a level
  that CURVES in the clock is refused at construction, naming the clock
  and the primitive, and a relation the CLOCK alone can move is now legal
  where one every source of which is a state stays refused. The clock is
  delivered to the pose through the hook the posing walk already has, so
  a request still costs ONE pose and a model with no clock takes exactly
  the path it took before. **Nothing stops a clock**: a time request is
  never clipped — a declared range is a mechanical stop and no interlock
  holds the next second — and a coordinate that leaves its range at some
  instant is an impossible pose whose request is refused whole.
  Correspondingly a coordinate whose compiled chain follows the clock is
  refused at simulation construction, by name, under the general rule
  that any free name surviving a chain that is not a bank id is refused.
  ``Time.running()`` is untouched in every particular — not its compile,
  not its tick, not its document, not its meaning — and so is every
  untimed and looping root.

* **A bound stops a clocked request on its path.** The originating
  project is ``projects/Calculators/Curta-Type-I-3x``, whose eight
  interlocks are each a ``Bound`` on a joint, each quoted from the
  manufacturer's booklet, and none of which needed a framework idea the
  framework did not already have. What it could not do was OBEY them: a
  request that would drive a mechanism through a stop was refused WHOLE
  and committed nothing, which is a machine no maker can operate. A
  declared ``range`` is now a physical STOP on a clocked request path.
  The moving driver's travel is CLIPPED to the point where the bound is
  met — exactly, solved and never searched — and the events are located
  on the clipped path only; a request stopped at ZERO travel is
  ADMITTED, moving nothing, firing nothing and reporting its stop, which
  is what an interlock does. ``move`` returns the same value object with
  two more fields: ``admitted``, the travel actually made in DESIGN
  units, and ``stops``, each naming the bounded coordinate, the side, the
  bound as it evaluated at the landing, the coordinate's value there, the
  input's value and the fraction of the requested travel; ``record=N``
  keeps a bounded ring ``sim.stops`` beside ``sim.commits``, which lifts
  the previous refusal of that name. Each bound is compiled ONCE, at
  construction, into one expression over the bank, by composing the
  relations that determine the coordinate — wirings, derived coordinates,
  ``law=`` relations and INTERMEDIATE PORTS alike — and the level is
  classified per driver exactly as a commit's ``at`` is: affine is one
  division, kinked is cut at its own breakpoints, a level that JUMPS is
  partitioned at its own surfaces and solved piece by piece, and a CURVED
  level is refused at construction by name. **No new locator, no new law
  inspection, no sampling, no bisection and no tolerance at all.** The
  bound is read as ``Time.running()`` reads it, with the REQUEST as the
  quantum the tick was: the bounded coordinate's OWN value is the value
  it held when the request started — which is what makes a ratchet's
  floor the last seated tooth, and what makes an interlock stating a
  FREEZE expressible at all — while each ``reads=`` coordinate takes its
  value along the path, a read of a declared driver or a declared STATE
  included. What the framework cannot follow it refuses at construction,
  by name, naming the joint, the side and where the chain broke: a
  bounded coordinate a ``simulate()`` binds by hand, a chain through a
  law that is not an expression, a ``Bound`` reading something no chain
  reaches. A ranged joint NOTHING binds — a decorative range on a part
  that rests — is admitted instead, compiled as the constant it is and
  examined by no request. During a REQUEST the clocked simulation is the
  SOLE AUTHORITY for the constraints it compiled: the pose that ends a
  request does not judge them, and the simulation judges them itself over
  the final bank through the same chain, so a commit that carries a
  coordinate out of range still refuses the request whole and commits
  nothing. A pose that is NOT a request — construction, ``state=``,
  ``restore`` — goes on being judged by the enumeration, unchanged in
  every particular, and so do an untimed root and a running one.

* **A state is a driver the machine writes, committed at an event.** The
  originating project is ``projects/Calculators/Curta-Type-I-3x``, which
  carries two models of one machine: a closed form that is fast and does
  not OPERATE — turning the crank past a revolution carries nothing
  forward, so the maker edits the registers by hand — and a running model
  that operates and costs about 0.73 s per 0.1 s Python tick. The machine
  between them is a CLOCKED one, and the framework had no word for it:
  ``Time.running()`` bundles a time base with a mechanics that retains
  EVERY coordinate and integrates EVERY law at a fixed cadence, while an
  untimed root has no memory at all. A third state discipline now sits
  between them, declared in the places the API already has.
  ``State(default, range=, unit=, dtype=, scale=)`` is declared beside a
  ``Driver``, takes exactly its arguments with exactly their meanings,
  reads ``self.units`` exactly as a driver's value does and carries the
  same instance-qualified id; everything that differs is about who writes
  it, and ``set_state``, an ``Instruction``, a control and ``drives``
  each refuse one by name.
  ``(crank & units & tens).commits((units, tens), at=strokes,
  law=registers)`` is the verb that writes it, beside ``drives`` in a
  class body, on the same ``&`` groups, with both factories following the
  law-factory protocol this layer already states: called ONCE, at
  realization, with the realized owners, returning a callable over the
  sources' values. No event object, no runtime handle, no per-relation
  protocol. ``Sim(model)`` takes NO ``dt``; ``sim.move(input, by=|to=)``
  moves one declared driver along a straight path, and every RISING
  crossing on it is located EXACTLY — one division on an affine level,
  one division per sub-interval on a kinked one, by the solver
  ``Time.running()`` already owns — and committed in path order, each
  event reading the state the previous one left. **No new locator, no new
  knob, and no tolerance at all**: two relations fire at one event
  exactly when their far-side landings are the SAME float, so ten
  requests of one revolution give the same events as one request of ten,
  which a tick-fraction tolerance could not have promised. A level the
  moving driver CURVES is refused at construction naming the driver and
  the primitive, rather than searched: a clocked model's whole value is
  that its events are exact. Only RISING steps fire — the requirement
  note assumed both edges do and the law neutralises the falling one, and
  the project spike measured that false: with ``floor(crank / 360)`` and
  no pawl, dragging the crank backwards commits a SECOND addition, 9 to
  18 — and a mechanism that wants the other edge negates its own level.
  A commit is evaluated at ONE POINT and never integrated, so a law made
  entirely of jumps is a perfectly good commit where a running law of
  that shape is refused as arithmetic, and ``at`` MAY read the state it
  commits, which is what the Curta's per-digit clearing threshold needs.
  SEVERAL relations may write one state, because the Curta's register
  digit is written at the stroke end AND at the clearing reach — two
  events, two inputs, and one relation states one ``at``; what is refused
  is two answers for one value at ONE landing, and it is the REQUEST that
  is refused, naming the state, both relations and the landing. Two
  children of one class each declare their own state, told apart by the
  PATH and never by the local name they share, which is what makes a
  register of seventeen identical wheels one written line. A committing
  relation whose sources are all STATES is refused at construction: its
  level can never move, so it could never fire.
  Between events nothing is retained: a pose is the existing untimed
  enumeration over the drivers and the states, ``time`` is not in the
  bank, and a clocked pose leaves ``self.time`` the symbolic ``$t``
  exactly as the build path does. Measured on the two geometry-free
  fixtures this cycle adds: **0.9 us per commit against 60 us per pose**,
  a request with no event 82 us and one with ten events 428 us — the
  commit is not the cost, the pose is, and a request pays for exactly one.
  **A tree that declares no State is unchanged**: the states are
  collected in the walk the enumeration already makes, no clocked code
  path is entered for an empty state table, the clocked module is never
  imported, and a stateless document is byte-identical to the one the
  same model published before this existed (verified against ``81c5364``).
  **A clocked model cannot be PUBLISHED yet**: the document version that
  carries declared states is a later cycle's, so every document producer
  refuses one by name — including ``solid snapshot --renderer web``,
  which stages its document without entering the symbolic walk at all.
  Rendering, assembling, STL building, ``solid test`` and an OpenSCAD
  snapshot are untouched. Also refused, each by name and each a later
  cycle's: a ``State`` under ``Time(loop=)`` (a loop replays from zero
  and would replay every commit) and under ``Time.running()`` (whose
  meaning is DEFINED as an ADR-121 self-read switch and deliberately not
  implemented); a bound as a stop on a request path, which stays the
  impossible pose it has always been — and a refused pose now refuses the
  whole request, leaving the bank, the tree and the record standing,
  rather than clipping the path where the machine stops; a port, joint
  coordinate or derived
  coordinate as a SOURCE; a broadcast ``commits``; a multi-input request;
  and an instruction or a control under a clocked root.

* **A kink is a cut, and a piecewise-affine quantity is solved.** Under a
  running root the run has to follow a quantity along each tick's path —
  a jump node's level, a law's skeleton, a determiner's value — and it
  SOLVED that quantity where it was affine in the sources and SEARCHED it
  everywhere else, at 64 samples per piece plus up to 64 bisection rounds
  behind each bracket. Every CALL counted as non-affine, so ``clamp01``,
  which is ``min(max(x, 0), 1)`` — two kinks whose three pieces are each
  perfectly affine — was searched. That is how the framework's own
  ``clamp``, ``ramp`` and ``piecewise`` are built, and how a motion
  profile is normally written. Now ``abs``, ``min`` and ``max`` are
  recognized as the CONTINUOUS SELECTIONS they are — each returns one of
  its operands exactly — so a quantity built over them is PIECEWISE
  AFFINE: its breakpoints are located exactly, in the graph's postorder,
  each from the two endpoint values of the sub-interval the kinks inside
  it have already produced, and every piece between them is solved as any
  affine one is. No sampling, no bisection, no new tolerance, no new
  knob, and nothing to declare. A kink breakpoint is NOT a crossing: the
  law is continuous there, so it is recorded nowhere, enters no partition
  an increment is summed over, moves no coordinate to the far side of
  anything and counts toward no limit — which is why every answer a
  machine gave before this is the answer it gives now. A law carrying no
  kink meets no new code. Measured on the ``CurtaInterface`` fixture, six
  dials cleared by one ``clamp01``-gated ring: **2 861 expression
  evaluations per tick and 28 ticks/s before, 603 and 130 after**, and
  the crossing the search reached 9.3e-14 from its exact answer is now
  8.9e-16 from it. A curved law — a ``sin``, a ``sqrt``, a product of two
  moving quantities — is searched exactly as before, including a kink
  over a curved operand: the classification is structural and
  conservative. **Nothing in a published document changes.** The
  document's ``affine`` flag stays the two-valued statement it always
  was, a piecewise-affine quantity publishes ``false``, no version moves,
  and a consumer that has not learned to cut at a kink goes on searching
  it — correct, and slower.
* **Only what moves along a tick's path is evaluated.** A searched
  crossing samples one graph 64 times per piece, and most of that graph
  never changes over one path with one branch reading: a sibling
  coordinate the tick does not move, a retained dial upstream of it, a
  branch a jump already decided for the piece. The run now decides,
  once per followed quantity per tick, which of a graph's nodes MOVE —
  a source whose increment is non-zero, plus the driven coordinate
  where a level is handed its own value per sample — and computes every
  other node ONCE, reading it back at every later point instead of
  recomputing it. The arithmetic is unchanged, node for node and
  operator for operator, so every crossing, landing, branch reading,
  increment, stop and refusal a machine gave before this is the answer
  it gives now, bit for bit. No sampling, no bisection, no new
  tolerance, no new knob, and nothing to declare; a machine whose
  followed quantities move entirely, or whose graphs are small, pays
  only the one classification walk it was going to make anyway.
  Measured on the originating Curta's clearing dials, whose laws reach
  through seventeen retained dials and fifteen carry sliders: **3.28 s
  per 0.1 s tick before, 0.73 s after** — the same committed snapshot to
  the byte. **Nothing in a published document changes**, and no
  evaluation COUNT a probe reports moves either; what falls is the cost
  inside one evaluation.
* The conformance corpus now **catches a consumer that runs a block's
  members in the order the document lists them.** The ``ShiftedCarry``
  scenario ADR-122 added to pin a block's order replayed green under
  that published listing regardless: its detent landed exactly on a
  tick boundary, so the order never mattered. Its script now crosses the
  gate strictly inside a tick, and a framework test replays it with the
  block ordered as published rather than per piece and asserts the two
  disagree.
* **A selection decides which sources a law reads.** A mechanism's
  dependencies may be SELECTED by where one of its own parts stands, so
  that the union of what it reads over every selection is cyclic although
  each selection's own dependencies are not: a Curta's fixed carry lever
  is tripped by the dial the carriage has brought under it and advances
  the dial beyond that one, and which dial is which follows the carriage.
  Nothing new is declared — the selection is the comparison the model
  already writes, a term multiplied by a gate on the coordinate that
  selects. Under a running root such a union is a **BLOCK**: one entry of
  the program, ordered once per PIECE of a tick rather than once per
  program, so the program as a whole is acyclic again and nothing outside
  a block changes. A **SELECTOR** is a jump node of a member's law whose
  level quantity reads no coordinate the block determines, and a source
  is **SWITCHED** when folding that node's branch to ZERO removes it from
  the law — which ``floor``, ``ceil``, a remainder's quotient and a
  comparison can do, because each holds its zero branch over an INTERVAL
  of its level, and ``sign`` cannot, because its zero is a single point.
  Over a stretch the selectors are located first, the stretch is cut at
  each of their surfaces, and on each piece the branches read at the
  MIDPOINT are SUBSTITUTED into every member's own integration rather
  than located again — so the order the block chose and the branch a
  member reads cannot disagree. A selection change ALONE moves nothing; a
  block relation binds NOTHING at rest, so every coordinate it drives
  needs the author's own guarded rest default; a selector crossing is a
  crossing and not a stop; a declared range on a block coordinate still
  stops it and an input reaching it only through an inactive selection is
  not stopped by it; and what the block commits for a coordinate a piece
  LANDED is the absolute value it advanced that coordinate to by the
  stretch's end, landing and later motion both. Refused at construction
  by relation identity: a wiring or a derived coordinate inside a block,
  a cycle no selection breaks, an intermediate among a block's driven
  ends, and a block member driving a group. A piece that still cannot be
  ordered refuses the TICK, naming the piece, the selector branches and
  the cycle, and commits nothing. **BREAKING for consumers:** a document
  whose program carries a block declares ``version: 7``, because the
  published ORDER of a block's members is a listing and not an execution
  order — a runtime that executed them in it would move the machine by
  whatever that order happened to give, silently, and by a different
  amount for each order it might have chosen. No key is added: a consumer
  re-derives the block from the edges' own ``needs`` and ``gives`` and its
  selectors from the published plans. A program with no block publishes
  the byte-identical version 6 or 5 document it always did, keeps its
  order and its identity, and pays nothing per tick.
* Fixed: a law that reads the coordinate it drives left that coordinate
  one ulp from where it stood on a tick in which a source moved but the
  branch-substituted law did not — ``(own + S) − S`` rounded whenever the
  law's value was comparable in size to the coordinate. The walk now takes
  the difference first, so a piece whose substituted law is unchanged
  leaves the coordinate at the exact float it held.
* A law may **read the coordinate it drives**. A coordinate named in a
  relation's source group AND as its one driven end is a READ of that
  end — ``(ring & wheel.turn).drives(wheel.turn, law=missing_tooth)`` —
  and what the law sees there is the value the coordinate HOLDS, never a
  value the same application is about to give it. That is the Curta's
  missing-tooth clearing rack: a rack turns a register dial only while
  its teeth reach it AND the dial is not already standing at its gap, so
  a dial clears from any digit, the ring sweeps on past a dial that has
  finished, a released ring keeps the partial clearing and an
  already-cleared dial is not turned again. The read must be a SWITCH —
  with every jump node replaced by its branch the law must no longer name
  the coordinate, and a bare ``%`` is not one — and the driven end must be
  a coordinate the run banks; both are refused at construction by
  relation identity. Over a tick such a law is integrated PIECE BY PIECE:
  the jump nodes that do not depend on the driven coordinate partition
  the path as they always did, and inside each of their pieces the ones
  that do are walked, their branches read at the piece's left end from
  the value the coordinate retains there. After a cut the coordinate is
  committed at the nearest representable value on the FAR SIDE of the
  surface, and the run commits that float — so a dial that reached its
  gap reads the same branch on every later tick and survives a snapshot
  and a restore bit for bit. A gate's disengaged state must therefore
  have WIDTH, the mechanism's own clearance, stated as a band about the
  zero and entered from either side. Such a relation drives ONE
  coordinate (a driven group naming one of its own members is refused; a
  broadcast is admitted, each copy reading itself), binds NOTHING at rest
  so the dial's rest value is the author's own guarded default, and is
  refused by name under any time base but ``Time.running()``. A self-read
  crossing is a crossing and not a stop; a declared range on the same
  coordinate still stops it and wins where both fall in one segment.
  **BREAKING for consumers:** a document whose program carries such a law
  declares ``version: 6``, because a runtime evaluating a law edge as the
  difference of its two endpoint evaluations would read it at both ends
  and move the part by a different mechanism in silence. A program with
  no self-read publishes the byte-identical version 5 document it always
  did, and a law with no self-read takes the same path at the same cost.
* A **marking**: what a rigid part carries on its surface, declared in
  its class body as ``digits = Marking(Svg('dial.svg'), Wrapped(...),
  color='#FFFFFF')`` beside its parameters and its children. The artwork
  is an SVG resolved against the module that declared the marking and
  reduced to its closed regions, holes nested and open paths ignored and
  counted; the placement is ``Wrapped`` onto a cylinder (artwork X is
  arc length, with a stated angular zero and an optional repeat pitch)
  or ``Flat`` on a plane, both in the part's own frame, so the part's
  placement carries the decal and nothing about time or a joint is
  involved. A marking adds **no solid, no part and no printed piece**:
  volume, bounds, STL and BREP bytes, piece id and every interference
  and connectivity verdict are what they are without it, and it does not
  key the part's artifacts. The build writes one surface mesh per
  marking beside the part's ``.stl``, at the nominal surface with no
  offset, following a wrap to the part's own tessellation precision, its
  triangles wound away from the part so a viewer can lift the decal
  clear without inspecting the part it belongs to; it has a currency of
  its own, so editing the artwork rebuilds only the
  decal and a lost decal comes back without re-deriving a solid, while
  editing the declaration rebuilds the part as any source edit does. A
  rigid node's published entry gains an optional additive ``markings``
  list (``name``, ``model``, ``color`` and the marking's own ``mtime``,
  with no placement and no ``piece``) that moves no document version, so
  a tree that declares no marking publishes the same bytes as before,
  and ``solid export`` copies each named marking under ``models/``. The
  browser viewer draws markings in its own release; until then a model
  that declares one publishes it and looks as it does today, and the
  OpenSCAD path does not draw them at all.
* **BREAKING:** OpenSCAD is no longer a ``solid develop`` viewer or automatic
  fallback. It was solid-node's first reliable viewer, but as machine
  simulation gained independent drivers, instructions and continuously
  evaluated flexible parts, the browser viewer became the faithful machine
  surface and the OpenSCAD GUI became a roadmap burden. Install
  ``solid-node[viewer]`` and run ordinary ``solid develop`` (or ``--web``), or
  use ``--no-web`` for the viewerless watch loop. ``OpenScadNode``,
  ``Solid2Node``, legacy SCAD evaluation, SCAD output and the default
  fixed-pose OpenSCAD snapshot renderer remain supported.
* **BREAKING:** the browser viewer is no longer part of solid-node. It is
  the separate ``solid-node-viewer`` package, licensed AGPL-3.0-only, and
  installed through the new ``viewer`` extra: ``pip install
  "solid-node[viewer]"``. The framework stays Apache-2.0 and complete
  for non-interactive use without it. ``solid develop`` requires the package;
  ``--web`` remains an explicit spelling of that default. ``solid export``
  (unless ``--no-widget``), the Sphinx directive, ``solid viewer`` and
  ``solid snapshot --renderer web`` need the extra and say so when it is
  absent; the snapshot default stays OpenSCAD regardless. The framework
  reaches the viewer through one entry point and runs it as a separate
  process; it imports none of its code. ``solid develop --debug-web`` is
  removed (run ``solid-node-viewer serve --build-dir _build`` under a
  debugger instead); the ``web-snapshot`` extra now installs
  ``solid-node-viewer[snapshot]``; ``solid viewer`` also reports the
  export page and the viewer package version. Wheels and source
  distributions of solid-node contain no JavaScript and building them
  needs no npm.
* The declarative node API: typed parameter declarations with a
  dimension algebra checked on import, derived formulas, children declared
  in the class body with ``repeat(count)`` for identical units,
  realization top-down from the root, identity derived by the framework,
  ``--set name=value`` on every node-loading command, an internal
  ``render()`` that may return nothing, ``omit()``, and ports bound by
  assignment. Additive: a class that declares nothing is unchanged. A
  migrated class re-keys its artifacts once if it used to omit a keyword
  or pass an integer where a float kind now resolves. A node metaclass
  must derive from ``solid_node.node.declarative.NodeMeta``.
* Follow-ups from the first project migrations: a class-body list
  comprehension over module-level values declares children instead of
  silently building shared instances; a ``Flag`` flows to a declared
  child; a declarative node may define ``check()`` for guards over
  several parameters, called once they are resolved and before any child
  is realized; the declaring page says where a once-only placement goes.
* Build parameters are imported from ``solid_node.parameters`` and are no
  longer exported by ``solid_node.node``: the kinds, the ``Quantity`` base
  and ``declared_parameters`` moved, with no re-export and no deprecation
  path, so an import line says which name builds the machine and which
  drives it. The surface was never released.
* ``render()`` builds the machine at rest and runs once per instance; a
  new ``AssemblyNode.simulate()`` runs after it on every instant, reads
  drivers, time and ports, and its operations compose inside the rest
  placement and are swept before the next run. A ``render()`` that
  reads a driver keeps working and warns once per class. ``omit()`` in
  ``simulate()`` raises. The ``render()`` rename is dropped.
* Piece identity digests the canonical oriented-triangle content of an
  artifact instead of its raw bytes (ADR-145): OpenSCAD 2021.01 writes one
  triangle set in a run-dependent facet order, which split two identical
  bushings into two pieces on the CI runner. Piece ids change once; fact
  records move to version 2.

0.6.0 (2026-09-01)
------------------

The release that makes a model a *machine*. Until now a solid-node model
moved as a function of one looping ``$t``; it can now declare named inputs,
be stepped deterministically in Python, and be driven by hand in the viewer.
Alongside that, three new kinds of part — laser-cut sheets, imported STL
meshes, and flexible parts whose shape is a function of machine state — and
an assembly assertion that knows about gravity. The build and the CLI also
got substantially faster on projects large enough for it to matter.

Breaking changes
~~~~~~~~~~~~~~~~

* **Reinstall required.** ``cadquery`` moves from 2.5 to 2.7 and
  ``build123d`` 0.10 joins it, so the shared ``cadquery-ocp`` binding moves
  from 7.7 to 7.8. Both libraries bind the same ``OCP`` module and the
  previous pin admitted no current build123d. Because ``cadquery-ocp`` is a
  large binary wheel and the two versions cannot coexist, upgrade by
  reinstalling the environment rather than in place. No project source
  changes.
* The published document schema moves from version 1 to version 2: every
  document now carries a ``drivers`` table, and operation expressions may
  name qualified driver ids as well as ``$t``. A document containing a
  flexible part declares version 3 instead — the producer emits the lowest
  version its content needs, so a model with no flexible part is the version
  2 it would otherwise have been. The bundled viewer renders versions 1, 2
  and 3, so documents published by earlier releases keep working; what does
  not work is the other direction. A 0.5.x viewer has no version gate at
  all, so pointed at a 0.6 document it will silently render part of a
  machine it cannot evaluate rather than refusing. Hosts pinning their own
  copy of the bundle must upgrade it with the framework. The declared viewer
  API version is 5, and this release's viewer refuses an unreadable schema
  version by name.
* ``export_node`` now leaves the node in symbolic time rather than in
  whatever pose the caller left it. ``solid export`` and the build and
  snapshot paths produce byte-identical output to before, so only a host
  calling ``export_node`` itself and then reusing the node sees the
  difference; such a host re-applies ``set_keyframe`` if it wants a numeric
  pose. See below for what this fixes.

New features
~~~~~~~~~~~~

* **Named drivers.** An assembly declares its inputs as class attributes —
  ``x = Driver(default=0, range=(0, 200), unit='mm')`` — and reads them back
  as attributes: ``self.x``, exactly as a port is read. A driver's value
  belongs to a bound snapshot, so assigning to one raises and names
  ``set_state``, reading an unbound one raises and names the driver, and
  declaring a driver whose name would shadow a node member (``render``,
  ``color``, ``time``, …) fails at class-definition time. ``time`` is now one
  driver among several rather than the only one.
* **Instance-qualified driver ids.** A printer whose X and Y axes are two
  instances of one ``Axis`` class addresses them separately:
  ``set_state(**{'x_axis.motor': 12.5})``. The qualified dotted id is one
  string by construction — the same id appears in the document's driver
  table, the simulation's state bank, and an instruction's targets — and a
  tree that cannot be qualified fails loudly instead of silently sharing one
  value between siblings.
* **Domain-typed ports.** ``Port`` with ``RotationalPort``,
  ``TranslationalPort`` and ``SignalPort``: unit-tagged value slots a node
  re-binds on every render, with declared unit conversion and a causal
  ``connect()`` for wiring one node's output to another's input.
* **A stepped simulation layer**, ``solid_node.simulation``. ``Driver``
  declarations and ``RampProgram``; ``Instruction``, naming driver targets in
  design units plus a duration; and ``Sim``, a fixed-``dt`` loop whose
  instants are integer tick counts, with events at ticks, deferred ``at(t)``
  actions, an ``every(period, fn)`` cadence, per-tick snapshot binding and
  trajectory recording. Integer-typed drivers ramp integer-exactly
  (``start + delta*k//n``) and land on target. Under a simulation
  ``self.time`` reads the stepped clock in seconds; the normalized 0..1
  ``$t`` animation path outside simulations is unchanged. ``ScenarioTest``
  runs scenarios under plain pytest and under ``solid test`` alike.
* **A driveable viewer.** The widget evaluates driver expressions, not just
  ``$t``, and the mount handle gains ``drivers()``, ``instructions()``,
  ``driver(id)``, ``setDriver(id, value)``, ``onDriverChange(fn)`` and
  ``trigger(name)`` returning ``{done, cancel()}``. A trigger runs the
  instruction's ramp client-side over its declared duration, landing exactly
  on target, with a later trigger replacing an active ramp. Which operations
  re-evaluate is decided by the free variables read off the parsed
  expression, so moving one driver does not recompute the rest of the tree.
  Cross-runtime agreement between the Python producer and the JavaScript
  evaluator is now pinned by tests rather than merely measured.
* **On-screen driver controls.** The widget shows one button per instruction
  and one slider with a numeric readout per driver declared at the focused
  assembly layer, labelled relative to that layer and shown in design units.
  A breadcrumb moves focus down into subassemblies that declare controls and
  back up. Scoping is strict: the root of a machine that declares everything
  on its children shows no controls, which is pressure to declare
  machine-level instructions on the machine. A host building its own UI on
  the programmatic API suppresses the chrome with ``driverControls: 'none'``.
  A document with no drivers looks exactly as it did before.
* ``Build123dNode``, a fifth leaf adapter backed by `build123d
  <https://build123d.readthedocs.io/>`_. Like ``CadQueryNode`` it is a front
  end over OCCT, so it produces exact geometry, persists a ``.brep`` beside
  its STL, and needs no OpenSCAD binary. ``render()`` may return a ``Part``,
  ``Solid`` or ``Compound``, or a ``BuildPart`` builder whose finished
  ``.part`` is taken; a sketch or curve is rejected naming the node, since a
  leaf is one part. Exact composition does not require one backend: a fusion
  may mix ``CadQueryNode`` and ``Build123dNode`` children and still fuse
  exactly into a single solid.
* **Sheet parts.** ``SheetLeafNode``, with ``Build123dSheetNode`` as its
  first concrete backend, authors a laser-cut part as a 2D ``profile()`` plus
  a declared ``thickness``. The base owns ``render()`` — the extrusion of
  that profile — so the solid you preview and the outline a cutter consumes
  cannot drift apart. Each sheet leaf writes a nominal, kerf-free ``.dxf``
  beside its STL and BREP, under the same freshness guard, with arcs
  preserved. A profile that is not exactly one planar face, one outer
  boundary with holes strictly inside, is rejected naming the node. Kerf
  compensation, SVG import, engraving, nesting and a production-export
  command are deliberately left out; the persisted exact profile keeps them
  all additive.
* **Imported meshes.** ``StlNode`` wraps an ``.stl`` declared by
  ``stl_source``, so a design published only as a mesh can be assembled and a
  new part can be designed to fit it. A non-watertight mesh fails at build
  naming the file and the defect, with
  ``require_watertight = False`` to admit one knowingly. A multi-body file is
  a part pack: ``body`` selects one component by index, and leaving it unset
  reports the count with a per-body inventory of centroid, bounds and volume.
  An optional ``adjust(self, mesh)`` hook corrects the mesh in code —
  scale, recentre, any trimesh operation — instead of via constructor knobs.
  ``StlNode`` participates in ``FusionNode``, which makes the enclosing
  fusion faceted and routes it through OpenSCAD and CGAL; that cost is the
  documented price of designing a part that fits a downloaded one.
* **Flexible parts.** ``FlexibleNode``, the non-rigid leaf that ADR-003 and
  ADR-008 deferred and ``LeafNode.time`` has been naming as roadmap work,
  with ``MolejoNode`` as its first adapter. A valve spring, timing belt, cable
  loom or filament path is a part whose *shape* is a function of machine
  state, not only of its placement: its geometry is a pure function of its
  declared ports' bound values. It never caches a rigid artifact, because its
  representation in the document is a `molejo <https://molejo.readthedocs.io>`_
  shape spec plus one expression per parameter rather than a mesh. The widget
  evaluates that spec into reused buffers, and only on frames where a free
  variable of those expressions actually changed. Exact geometry comes from
  molejo's OCCT evaluator, and the OpenSCAD path gets per-binding snapshot
  meshes.
* **Assemblies are checked against gravity.** ``assertAssemblySupported(node,
  gravity=(0, 0, -1), max_drop=1.0, ground=None, supports=None,
  stability_margin=0.0)`` selects the same topmost rigid solids
  ``assertNoSolidInterference`` compares and proves two things about them.
  First, support reachability: displaced by ``max_drop`` along gravity, every
  solid lands on another with positive volume, and every solid reaches a
  grounded seed through those "rests on" edges — so a part left floating in
  space fails. Second, static equilibrium: a distribution of unilateral
  push-only contact forces over the detected contacts must balance every
  solid's gravity wrench, force *and* torque, for the whole assembly at once,
  decided by one deterministic linear program. A bar supported at one end
  only fails; a tall solid toppling off a small footprint fails. On failure
  the assertion names which solids could not be balanced and whether force or
  torque balance failed. ``ground`` anchors named solids with bolted
  semantics, ``supports`` declares press-fit or glued holds the geometry
  cannot prove, and ``stability_margin`` shrinks each contact patch so
  knife-edge balances can be rejected. Friction, adhesion and dynamics remain
  out of scope, and the docstring says so.

Correctness and reliability
~~~~~~~~~~~~~~~~~~~~~~~~~~~

* Artifact freshness no longer goes through floating-point mtimes. Source
  times are read as integer nanoseconds and artifacts stamped with them, so
  the value the framework writes is the value it read. The float detour lost
  a sub-quantum remainder that the filesystem then truncated, leaving the
  artifact *below* the stamp it was given: on a millisecond-resolution
  filesystem caching stopped working altogether and every build rebuilt
  everything. Measured natively, 50 of 100 whole-millisecond stamps lost a
  millisecond through the round trip; a 25-generation probe under Pyodide's
  MEMFS failed freshness 13 times, always by exactly one millisecond, against
  0 of 25 on ext4. Freshness stays *exact equality* — no tolerance window is
  introduced, because the failure being fixed is a spurious rebuild and a
  tolerance would trade it for a stale artifact reported as current.
* ``manifold3d`` became a conditional dependency of the faceted mesh path,
  resolved at the operation that needs it with one error naming what needed
  it and why, on the model ADR-046 already established for the OpenSCAD
  binary. It was imported at module scope in ``solid_node.test``, so a
  project whose model is entirely exact — every comparison decided by the
  OCCT kernel, never reading a mesh — could not run *any* geometric
  assertion without the compiled wheel, and on a platform with no wheel
  (WebAssembly) lost ``assertNotIntersecting``, ``assertJoined`` and
  ``assertNoDisconnectedSolids`` too.
* ``clear_keyframe()`` joins ``set_keyframe(time)`` as its explicit inverse,
  returning an assembly subtree to symbolic ``$t``. ``set_keyframe`` was a
  one-way door: once ``time`` was a float, ``76.0 * self.time - 38.0``
  evaluated inside user ``render()`` code and the symbolic form no longer
  existed anywhere for the serializer to recover.
* The viewer reads a leading negative term the way it is written. Its
  expression parser took a unary operator's operand to be the whole
  expression beside it, so ``-100.0 + x`` was read as ``-(100.0 + x)`` and
  the sign of a driver's coefficient changed. A negative literal heads a sum
  whenever a part is placed from a rest on the far side of the origin, which
  is ordinary. The cross-runtime parity corpus gains fourteen
  producer-computed cases of that shape, and all 265 distinct expressions the
  Metamaquina 2 example publishes now agree between the Python producer and
  the viewer's parser, where one did not. Separately, ``^`` under a leading
  minus is now emitted the way OpenSCAD and Python both bind it; nothing
  solid-node emits reaches that path, but a hand-written expression does.
* The viewer refuses a flexible part's shape spec that its bundled evaluator
  cannot read, by name and once at construction, exactly as it already
  refused an unevaluable ``tech``. Such a spec previously escaped as a raw
  error out of the evaluator inside the render loop, naming no node and
  arriving on a frame rather than at load. The viewer still never parses a
  version itself; it asks the evaluator and repeats the answer.

Performance
~~~~~~~~~~~

* The ``solid`` command no longer pays for the whole CAD stack to answer a
  question that does not need it. Every invocation imported all seven command
  modules and every backend, whichever command was asked for; commands,
  backends and the test framework are now imported at the point of use.
  ``import solid_node.cli`` goes from 3.48 s to 0.002 s (77 modules rather
  than 2227) and ``solid viewer`` from 3.79 s to 0.044 s. A project built
  entirely from ``Solid2Node`` imports no CadQuery at all; one that uses
  CadQuery still does. Nothing became optional, and no grammar, help text,
  option, exit code or public API changed.
* The source-closure package lookup is indexed instead of rescanned.
  Resolving a module's package walked all of ``sys.modules`` calling
  ``realpath`` on each entry, once per call — a cost that scaled with
  whatever the interpreter happened to have imported, for an answer that
  does not depend on it. On a 567-node project that was 341169 ``realpath``
  calls and 21.8 s of 22.4 s of node construction. A cold ``load_node`` goes
  from 19.4 s to 4.8 s and a no-op ``solid build`` from 23.4 s to 8.0 s, with
  every published artifact identical by SHA-256 and every node carrying the
  same source closure.
* An artifact whose sources were rewritten but not changed is restamped
  rather than re-derived. Currency is mtime equality, which is precise about
  edits and blind to content, so a clone, branch switch, stash pop or restore
  re-derived everything. When mtime equality fails, a digest of exactly the
  tracked sources is compared against the digest recorded when the artifact
  was written, and a match restamps. The hit path opens nothing, so the
  common case is unchanged, and the fallback is stricter than the rule it
  stands behind — byte equality, not timestamp equality. A 22-part CadQuery
  project rebuilt after a full timestamp rewrite goes from 35.70 s to 5.83 s,
  and a relocated copy builds in 5.92 s.

Packaging, documentation, and maintenance
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

* solid-node now depends on `molejo <https://pypi.org/project/molejo/>`_ with
  its ``brep`` extra. ``MolejoNode`` reaches for molejo's OCCT evaluator at
  import and ``solid_node.node`` imports the adapter, so ``brep`` is required
  rather than optional. The bundled viewer depends on the ``molejo`` npm
  package for the same reason, and bundles it. Both are pinned to molejo's
  minor, because a molejo minor carries the shape-spec version it implements
  and this framework's documents name that version.
* molejo 0.2 renamed the token a document declares its spec version with:
  the integer ``1`` or ``2`` is now the ``MAJOR.MINOR`` string of the release
  that minted it — ``"0.1"``, ``"0.2"`` — and the integer form is refused
  rather than aliased. solid-node never writes that field, so the change
  reaches nothing but test data and the parity fixture, which was regenerated
  rather than hand-patched and came back differing in exactly that one line.
  Documents this release publishes carry whichever version their content
  needs, and molejo 0.2 reads both.
* The user documentation now tells the 0.6 story rather than the 0.3 one.
  The entry surface — index, why, quickstart, README and status — leads with
  drivers, simulation and the driveable viewer; two new tutorials cover
  driving a machine and scenario testing, since ``solid_node.simulation``
  appeared in no page at all; and the guides' stale claims are corrected
  throughout, including the viewer API and document schema versions a host
  needs to know. `Metamaquina 2 <https://github.com/LibreSolid/Metamaquina2>`_
  — a real open-hardware printer with X/Y/Z drivers, root instructions and
  flexible filament, belts and springs — joins the V8 engine as a second
  worked example, and both are exported by the documentation build. A
  narrative announcement is at ``docs/releases/release-0.6.md``.
* Internal: the exact-adapter contract (``exact``, ``shape()``,
  ``as_scad()``) moved to a shared ``ExactLeafNode`` base rather than being
  duplicated in ``CadQueryNode`` and ``Build123dNode``. No project-visible
  effect: both adapters keep their name, import path and behaviour.
* The driver readout in the viewer holds still under a drag: fixed decimal
  places, a fixed-width right-aligned number column with room reserved for a
  minus sign, tabular figures, and the unit in its own segment. Previously
  the string was written with trailing zeros stripped, so the number and
  everything laid out beside it jumped horizontally while the maker was
  trying to land a value.

0.5.1 (2026-08-18)
------------------

Packaging, documentation, and maintenance
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

* The project's ``Homepage`` metadata pointed at
  ``github.com/lfagundes/solid_node``, which returns 404. It now names the
  repository, ``github.com/LibreSolid/solid-node``. The 0.5.0 page on PyPI
  keeps the dead link, since release metadata is immutable once published.
* The Read the Docs build ran the V8 example export with the ``root``
  argument that 0.5.0 removed, so every documentation build since has failed
  with ``Error loading node: No module named 'root'``. The export now
  resolves the model from the example's ``[tool.solid-node]`` manifest, as
  the GitHub Actions workflow already did.
* Added ``context7.json`` so Context7 indexes the repository with the npm
  viewer trees, OpenSpec records, tests, and generated exports excluded.

0.5.0 (2026-08-17)
------------------

Breaking changes
~~~~~~~~~~~~~~~~

* A project now declares its model in a ``[tool.solid-node]`` table of its
  ``pyproject.toml``, and the framework discovers the project root from the
  nearest ancestor ``pyproject.toml`` carrying that table instead of assuming
  the current working directory. Commands consequently give the same answer
  from a subdirectory as from the root, where ``source_closure`` used to
  truncate silently and report stale artifacts as current.
* Node-scoped commands take an optional *reference* — a qualifier
  (``package.module:Class``), a Python file path, or a path plus class — and
  fall back to the manifest's model when it is omitted. The fixed
  ``root/__init__.py`` entry point, the directory-to-``__init__.py``
  coercion, and the ``NODE`` marker are all removed: a caller that can name a
  class never needed the file to name it. ``solid new`` scaffolds the new
  layout and manifest.
* ``solid test`` now loads *every* ``TestCase`` in a companion file rather
  than the first. Existing single-node projects are unaffected, but a
  multi-node module needs work: a case beside one **fails the whole run
  before any test executes** unless it declares its node, which is a hard
  error rather than a test failure::

      from .valve import ValveMotion

      class ValveMotionTest(TestCase):
          node = ValveMotion

  Without it: ``Error: ValveMotionTest must declare node; candidates: Valve,
  ValveRetainer, BucketLifter, ValveMotion``. Migrating the V8-engine example
  took two lines in each of seven files. Expect cases that were silently not
  running to run for the first time, and to fail: one of them had been
  asserting a design that its own guard rejected, unnoticed.
* Geometric questions are answered exactly wherever both compared nodes are
  exact. Every ``CadQueryNode`` is exact, so verdicts change in both
  directions: real sub-facet interference the mesh path missed now fails, and
  nominally exact fits that failed only on facet phase now pass. Projects can
  retire their tessellation epsilons; ``volume_epsilon`` is ignored, with a
  warning, when every comparison in the call routed exact.
* A failed build now leaves a partially updated model in ``_build`` rather
  than the previous complete artifact set. The 0.4 guarantee that the last
  successful set survives a later failure is withdrawn (ADR-030 reversed by
  ADR-038); in exchange, every individual artifact is written whole or not at
  all, and a successful build sweeps artifacts its manifest no longer
  references.
* A fused solid's STL bytes change, because an all-exact fusion is now
  tessellated by OCCT rather than compiled through OpenSCAD and CGAL.
* ``assertNoPairwiseIntersections`` is deprecated in favour of
  ``assertNoSolidInterference``; it still works and now warns about its
  leaf-based quadratic behaviour. Removal is deferred to a later release.

New features
~~~~~~~~~~~~

* ``solid build [reference]`` runs the ordinary build pipeline once,
  publishes, and exits — no viewer, no watcher. An unresolvable model exits
  with status 66 (``MODEL_NOT_FOUND``).
* ``solid develop --no-web`` runs the watch-and-rebuild loop with no viewer,
  leaving ``SOLID_NODE_PORT`` free for a host that renders the published
  build directory itself, and ``--callback URL`` POSTs that URL after the
  initial build and every later successful rebuild. Callback delivery is best
  effort and never stops development.
* ``solid snapshot --renderer web`` renders through the packaged viewer in
  headless Chromium and captures a real alpha channel, for hosts that
  composite the image onto their own surface. Install with
  ``pip install "solid-node[web-snapshot]"`` and ``playwright install
  chromium``. The OpenSCAD renderer remains the default and the fast
  inspection path; the web renderer never silently falls back to it, and
  rejects by name the options a browser cannot honour.
* ``solid viewer`` reports the installed viewer bundle's path and declared
  API version, so another program can obtain a viewer from an installation.
* Nodes expose exact geometry: a read-only ``exact`` property, a ``shape()``
  accessor returning the node's own OCCT solid in its local frame, and a
  ``.brep`` artifact written beside the ``.stl`` for every exact rigid node.
  A ``FusionNode`` whose subtree is exact composes its children with an OCCT
  fuse instead of launching OpenSCAD.
* Published documents carry a ``pieces`` inventory: one entry per distinct
  *printed piece*, identified by a content fingerprint of its built STL, with
  display name, contributing source files, instance count, bounding extents,
  volume and watertightness. Every rigid node in the tree carries a ``piece``
  reference. Geometrically identical solids are one piece however the code
  was factored; mirrored parts stay distinct. Purely additive.
* New geometric contracts: ``assertNoDisconnectedSolids(node)`` proves each
  printed solid is one connected body, ``assertNoSolidInterference(node)``
  proves the assembled solids do not occupy the same material, and
  ``assertJoined(node1, node2, min_weld_volume=0.0)`` proves two features
  genuinely reach each other. ``solid new`` scaffolds ``test_solid_integrity``
  and ``test_assembly_integrity`` so every new project has both from the
  start.
* OpenSCAD is now a conditional dependency, required only by the paths that
  invoke it — Solid2/OpenSCAD leaves, faceted fusions, symbolic Solid2
  values, the OpenSCAD GUI viewer, and the OpenSCAD snapshot renderer. An
  all-exact CadQuery project builds, tests and publishes without it, and a
  path that does need it reports what needed it and why instead of raising a
  bare ``FileNotFoundError``. (``JScadNode`` carries the same problem with the
  ``jscad`` binary; that is left to a later release.)
* One reusable viewer package now serves every surface — static exports, the
  Sphinx directive and ``solid develop`` — replacing three separate copies of
  the renderer. ``mount()`` returns a handle (``dispose()``, ``view()``,
  ``reload()``, ``apiVersion``) with targeted updates, assembly metadata, and
  subtree focus and visibility controls. The declared viewer API version is
  4. The published bundle, its global, its auto-mount attribute and its query
  parameters are unchanged.
* The development viewer gains inherited colours, lights, a fitted camera and
  the shared animation controls, because it renders through that same
  package. Exported models with no explicit or inherited colour are rendered
  with the development viewer's normal-based material rather than appearing
  untextured.
* Every successful build publishes a complete viewer-readable snapshot,
  including the animation cadence (``fps`` and ``frames``), so a host can
  serve the model straight from the build directory with no source import.

Correctness and reliability
~~~~~~~~~~~~~~~~~~~~~~~~~~~

* A node now tracks the project modules its source imports, not just its own
  file (ADR-033). Editing a module that holds shared geometry but defines no
  node — the conventional ``kinematics.py`` — used to move no tracked mtime,
  so every artifact went on reporting up to date and ``solid develop`` never
  saw the edit; it now invalidates exactly the nodes that import it. Two
  consequences worth knowing: ``assemble()`` may call ``render()`` zero times
  rather than exactly once, so anything relying on a render side effect is
  affected; and a node whose geometry depends on something a static import
  walk cannot see — a data file read at runtime, a module reached through
  ``importlib``, an environment variable — can look current when it is not,
  where the old unconditional render hid it. An existing build directory
  rebuilds once as the corrected source set takes effect.
* Every process that renders artifacts for a project takes an advisory
  ``flock``, so exactly one build runs at a time per project and a build
  finishing late can no longer overwrite a newer model. A second builder
  queues rather than failing; one that finds the project already current, or
  its own source superseded while it waited, stands down. The lock covers the
  build only — ``solid develop`` releases it before waiting for the next
  edit, and ``solid test`` before running tests.
* A self-contained export now renders when served from anywhere but a server
  root. A document URL with no directory component resolves models beside the
  document rather than at the domain root, which is why the V8 engine example
  embedded in the published documentation returned 404 for every mesh.
* An explicit reference can name a node class defined in another project-local
  module, so a package facade no longer needs a meaningless local subclass.
* ``FusionNode`` rejects a non-rigid child instead of silently flipping itself
  non-rigid and producing no STL.
* The viewer no longer refetches geometry an artifact update has just
  fetched, and a failed targeted update leaves the previously rendered model
  on screen with the handle still usable.
* ``solid snapshot`` holds the project build lock while preparing its node,
  releases it before rendering, and defaults ``-o`` from the resolved node
  rather than ``snapshot.png``.

Performance
~~~~~~~~~~~

* The up-to-date check now runs *before* ``render()``, so caching finally
  pays: a no-op rebuild of a CadQuery-heavy project cost the same as building
  it from scratch (19.8 s either way) and now costs 3.2 s. ``CadQueryNode``
  and ``JScadNode`` no longer rewrite an artifact that is already current.
* The viewer updates in place instead of rebuilding the scene. A changed
  artifact is refetched alone and swapped into every node referencing it, and
  a document change reconciles the tree, fetching geometry only where
  ``(model path, mtime)`` genuinely moved — so an operations-only or
  colour-only edit costs no fetch at all. On a 113 MB, 55-STL assembly the
  old full reload re-parsed and re-uploaded everything to show a
  one-leaf difference.
* ``assertNoSolidInterference`` dropped its global batch-union volume
  certificate, whose cost scaled with total assembly triangle count whether or
  not anything was wrong. On a clean 125-solid, 1.02M-triangle assembly the
  certificate cost 273 ms against 2 ms for the sweep-and-prune plus exact
  narrow phase that actually finds and names the interference. The broad
  phase's conservatism is now proved differentially in the framework's own
  suite instead of being re-tested at every project's expense.
* The exact geometry path costs about 2× the mesh path on assertions
  (6.15 s via Manifold against 12.2 s via OCCT on the full V8 engine at one
  instant, identical verdicts), but its cached artifact is cheaper than the
  STL beside it: 4 ms write, 2 ms read, 165 KiB, against 112 ms, 9 ms and
  469 KiB.

Packaging, documentation, and maintenance
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

* The built viewer bundle now ships inside source distributions and wheels,
  so a fresh installation has a viewer: ``solid export`` can copy one and the
  Sphinx extension can complete a ``--no-widget`` export.
* New optional extra ``solid-node[web-snapshot]`` for the browser snapshot
  renderer, whose Chromium download stays separate.
* The development loop's per-node HTTP API under ``/node`` and the browser
  modules that consumed it are removed, along with the dependencies they
  carried (``three``, ``jokenizer``, ``re-resizable``, ``react-ace``,
  ``ace-builds``, ``react-router-dom``). No published document, URL or CLI
  surface changes.
* Projects scaffolded by ``solid new`` ignore ``__pycache__/`` and ``_build*``.
  An existing project gets ``_build*`` recorded in ``.git/info/exclude`` on
  its next build, leaving its tracked ``.gitignore`` untouched; because that
  file is per-clone, an older project may need the pattern added to
  ``.gitignore`` when cloned elsewhere.
* ``README.rst`` states OpenSCAD as conditional on the backends a project
  uses, documents working on solid-node itself, and the hosted documentation
  builds its embedded exports from source in CI. The obsolete Read the Docs
  configuration is removed.

0.4.0 (2026-07-20)
------------------

* Relicensed from AGPL-3.0 to Apache-2.0, with consent from all contributors
* CLI grammar flip: commands come first, ``solid <command> <node>`` (breaking change)
* New ``solid new`` command to scaffold a starting project structure
* Added static ``solid export`` manifests, STL exports, an embeddable viewer
  widget, and Sphinx embedding support
* Added symbolic degree-aware math and expanded kinematic-fit assertions
* Improved animation correctness, node identity, test-runner behavior, and
  developer reload resilience
* Improved mesh and assertion performance through caching, single-matrix world
  transforms, and AABB broad-phase culling
* Migrated packaging to ``pyproject.toml`` and expanded API and tutorial
  documentation

0.3.0 (2026-01-14)
------------------

* Snapshot CLI for headless PNG rendering (enables AI agent workflows)
* Lean architecture: removed broker, git, refactor modules (ADR-018)
* Full license attribution in CREDITS.md
* License headers on all source files

0.2.0 (2025-02-25)
------------------

* JScadNode adapter for JSCAD backend, plus further work on OpenScadNode
* API reference documentation building on Read the Docs

0.1.0 (2025-02-01)
------------------

* Stable multi-backend architecture (SolidPython2, CadQuery, OpenSCAD)
* Web-based 3D viewer with React/Three.js
* Development server with filesystem monitoring and hot-reload
* Test runner for CAD projects
* STL generation with background optimization

0.0.8 (2024-12-15)
------------------

* Pre-release with improved documentation
* Bug fixes and stability improvements

0.0.1 (2023-07-13)
------------------

* First release on PyPI, with basic structure:
  * Develop using SolidPython and CadQuery combined
  * Filesystem monitoring triggering transpilation to openscad and stl building
  * Background optimization
  * Spatial calculations with trimesh
