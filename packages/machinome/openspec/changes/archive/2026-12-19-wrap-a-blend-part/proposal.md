## Why

The project `pobeda-car-1955` (the GAZ M-20 Pobeda reconstruction, in the
catalogue's `engines-reconstruction` repository) authors the outer panels of
its body as seven Blender masters,
`simulation/body/{front,shell,tail}/skin/*.blend`, 902 277 bytes together
when they were read for this change on 19 December 2026, as working files
not yet committed beside the project's commit `e7c29b9`. The framework cannot
read a Blender file, so the project keeps a hand script,
`tools/export_body.py`, that a person runs in Blender to write twelve STLs
beside the masters, 28 004 608 bytes together, and the model wraps each STL with
`StlNode` (`simulation/body/skins.py`, whose `HandedSkin(StlNode)` mirrors a
right-hand mesh across Y for the left side; `front/wings.py`, `front/mask.py`,
`shell/crown.py`, `shell/screen.py`, `shell/sides.py`, `tail/quarters.py`,
`tail/lid.py`). Its `docs/body/surfaces.md` describes the edit-and-export
procedure, an `stl_name` custom property marking which objects are exported.

The finding: a generated, code-derived mesh is kept in the source tree beside
its master, 31 times the masters' size, and it goes stale unless a person
remembers to run the export after every edit. When read, the STLs were
working files like the masters; later the same day the project committed both
together (`6cf9559`, the twelve STLs at the same 28 004 608 bytes, the masters
re-saved at 902 140). The project's own surfaces page already records that
Blender "can vary the last digits of evaluated coordinates on re-export", so
every re-export also churns the committed meshes. A file derived from the
repository is not source and is not to be committed (the pilot's ruling of
20 November 2026).

What the project does with the result, in its own repository after this
change: every `stl_source = "skin/<x>.stl"` becomes
`blend_source = "skin/<y>.blend"` (with `blend_object` where a master holds
several parts), and the twelve STLs, `tools/export_body.py`, the `stl_name`
property and the export procedure go away. The pilot approved the interface
below on 19 December 2026.

## What Changes

- **`BlenderNode`**, a new leaf in a new node package,
  `machinome-node-blender`, at `machinome.node.blender`, installed by the
  framework's new extra `blender`:

  ```python
  from machinome.node.blender import BlenderNode

  class Wing(BlenderNode):
      blend_source = "skin/wing.blend"

  class Top(BlenderNode):
      blend_source = "skin/canopy.blend"
      blend_object = "Roof, cant rails and rear pillars"
  ```

  `blend_source` is a committed `.blend`, relative to the declaring module's
  directory, admitted like every other source file (declared, present, a
  file, inside the project). `blend_object` names one mesh object by its
  Blender name, and may be omitted when the file holds exactly one mesh
  object that renders. When the part's artifact is stale, the node runs the
  `blender` program in the background, on one thread so that the same file
  gives the same part on every build, which evaluates the object as the
  Pobeda's exporter did (modifiers applied as the viewport shows them, the
  object's placement in the scene kept, Z up, no axis conversion), and the
  node writes the result, in millimetres through the scene's unit scale, as
  its own STL artifact. The stale parts of one file built together share
  one run of Blender (design.md Decision 6), so a master of many parts
  costs one run, not one per part.
- `adjust(self, mesh)` and `require_watertight`, exactly as on `StlNode`.
- **Refusals**, each naming the node: no `blender` on `PATH` (saying what to
  install); Blender failing or not finishing; a file with no such object, no
  object that renders, or several and no `blend_object` (each with the file's
  inventory: name, type, renders or not, modifiers, bounds); a named object
  that is not a mesh; an object Blender does not evaluate because it is
  disabled in the viewport; a file carrying Python that Blender did not run
  (a script registered to run on load, a driver expression that needs
  Python), which can leave the part other than its author sees it; a mesh
  that evaluates to nothing or is not watertight.
- Importing the module, declaring a class and constructing a node run no
  Blender and need none.
- **Records**: the imported-parts how-to gains a section, the API reference
  and the backends table a row, the extras table an entry; both changelogs
  under `Unreleased`; the public-contract skill; the repository's package
  registrations (workspace, lock, extras, version bump, Makefile,
  `scripts/check-dist`, README, contributor guide); `CREDITS.md`; an ADR
  after implementation.

Not in this change (no project needs them): colour from Blender materials;
curve, text, metaball or other non-mesh objects; joining several objects into
one part; selecting by collection or custom property; passing parameters into
Blender; choosing an animation frame or shape key; render-mode evaluation;
tracking a `.blend`'s linked libraries; choosing a Blender executable other
than `blender` on `PATH` (no `MACHINOME_BLENDER`); a `vet` rule for
`blend_source`.

## Capabilities

### New Capabilities

- `blend-import`: a part that is one mesh object of a committed Blender file:
  the declaration and its admission, what is evaluated and in which units,
  object selection and the inventory, the artifact and what makes it stale,
  Blender as an external program found on `PATH`, `adjust` and the
  watertight gate, mesh-only participation, and the refusals.

### Modified Capabilities

- `node-model`: "Each leaf type is one module under the node package" — the
  table of supported node types gains the row `machinome.node.blender` (a
  package) defining `BlenderNode`, shipped by `machinome-node-blender`. "A
  source-bound leaf names its missing file" — `BlenderNode` (`blend_source`)
  joins the adapters that refuse an undeclared, missing, non-file or
  out-of-project source at construction, before any process starts.
- `kernel-extras`: "The CAD kernels are extras, not required dependencies" —
  the extra `blender` installing `machinome-node-blender`, which requires the
  framework, `trimesh` and `numpy` and checks no kernel (Blender is a program
  no extra installs); "The core imports no kernel outside its kernel
  modules" — the Blender package imports none; "An absent node package is
  refused by its extra at its import" — the Blender package is refused by
  `machinome[blender]`.
- `framework-identity`: "The framework is the package directory
  `packages/machinome` of a monorepo" — `machinome-node-blender` is an
  extension package, a package directory with its own `__init__.py`, and
  `scripts/check-dist` smokes it through the `blender` extra.
- `framework-contributor-guidance`: "The contributor guide states the
  monorepo's development setup" — the pip line installs
  `packages/machinome-node-blender`.
- `user-documentation`: ADDED "A part from a Blender file is documented".

`stl-import`, `step-import` and `leaf-contract` are unchanged: the new node
uses the leaf contract's declared members only (`publish_artifact`,
`get_source_file`, `files`) and the external-source identity mixin; `vet` is
unchanged (design.md, Open Questions).

## Impact

- **New package.** `packages/machinome-node-blender/`: `pyproject.toml`,
  `README.md`, the links `LICENSE` and `LICENSES`,
  `machinome/node/blender/__init__.py` (`BlenderNode`) and
  `machinome/node/blender/worker.py` (run by Blender's own Python only).
- **Core.** `machinome/node/supported.py` (one row); the framework's
  `pyproject.toml` (the `blender` extra, `all`). No core module changes
  otherwise; no name is reserved on the node base.
- **Public names added.** One: `BlenderNode`. `blend_source` and
  `blend_object` are this node type's own class attributes, as `stl_source`
  and `body` are `StlNode`'s. No exception class is added.
- **Repository.** Root `pyproject.toml` and `uv.lock`, `.bumpversion.cfg`,
  `Makefile`, `scripts/check-dist`, `README.md`, `CONTRIBUTING.rst`,
  `HISTORY.rst`. The CI workflow is not changed: its test job has no
  `blender`, and the tests that need Blender skip there (design.md
  Decision 11).
- **Tests.** A new `tests/test_blender_node.py` with its fixture project,
  whose `.blend` files Blender generates at test time from a committed script
  (none committed); the roster tests that spell the package set.
- **Dependencies.** No new third-party Python package: `trimesh` and `numpy`
  are already the core's. Blender itself is a program no extra installs.
- **Records.** The manual (`howto/imported-parts.rst`, `howto/backends.rst`,
  `reference/api.rst`, `_ext/manual_extras.toml`, `project/changelog.rst`),
  `docs/architecture.md`, `CREDITS.md`, the public-contract skill, a new ADR
  under `docs/adrs/NODE/`.
- **Validation in the originating project.** Read-only: the Pobeda's seven
  masters copied into a scratch project, its twelve parts and one handed part
  built from them on this bench and compared with the project's STLs
  (tasks.md 6.2; design.md Decision 1 measured that comparison already).
  After the project replaced its seven masters by one master of 99 parts
  (its commit `758fd77`), a copy of that master and its 99 parts, built in
  a scratch project and compared with the project's 99 STLs (tasks.md
  10.6). Nothing is written in the project.
- **The Pobeda's migration is not part of this change.** The project moves
  from its STLs to `BlenderNode` in its own repository, by its own agent, on
  the pilot's instruction, after this change; it is not a task here and gates
  neither this change's archive nor its integration.

## Authorization and review

On 19 December 2026 the pilot asked for a `BlenderNode` so that the Pobeda's
exported STLs live in the build and not in the source, approved the interface
above as proposed in the workspace conversation, and instructed: implement
the framework side only, do not touch the Pobeda project, and work under the
Opus subagent discipline (one Opus agent proposes, another applies, the
workspace agent reviews both). That instruction authorizes the proposal and
its application in advance; the review below is an agent's review standing in
for ratification under that delegation, not the pilot's reading of this text.
Integration, pushing and publishing are not authorized by it.

The review of the first draft returned eight findings, all resolved in this
text: the Pobeda's migration removed from the tasks; a scenario that depended
on the project's files removed from the baseline delta; continuous
integration left unchanged; Blender run on one thread after measuring that it
makes a rebuild bit-identical; a file whose Python Blender did not run
refused, after measuring that such a driver changes the part silently; the
tasks shaped for one applier; no timing in the manual; and the record of when
the project's files were committed corrected.

The review of the implementation (tasks.md groups 1 to 9) found it correct
and found the design's Decision 6 overtaken: while the change was applied
the project replaced its seven masters by one of 99 parts, and the
implementation, starting Blender once per part, built them in 347.7 s
against 3.2 s for the project's own exporter, on every save of the master.
Decision 6 was revised by a second proposing agent, on measurements, to one
Blender run per file in a build, the approved interface unchanged, and
applied as tasks.md group 10. The planning commit is not amended: the
revised planning artifacts travel with the implementation commit.

Decisions made in review that the pilot may reverse: one Blender run shared
by the stale parts of a file, in place of one run per part (design.md
Decision 6); the Blender tests skip
in continuous integration instead of installing Blender there (design.md
Decision 11); `machinome vet` does not judge `blend_source` (design.md, Open
Questions).
