# framework-identity Specification

## Purpose
TBD - created by archiving change rename-framework-to-machinome. Update Purpose after archive.
## Requirements
### Requirement: The framework has one Machinome identity

The framework distribution SHALL be named `machinome`, its import package
SHALL be `machinome`, its executable SHALL be `machinome`, and its source
repository SHALL be `machinome/machinome`. Current product metadata,
documentation, diagnostics, templates and integration contracts SHALL use
those names.

#### Scenario: A user installs and imports the framework

- **WHEN** a user installs `machinome`
- **THEN** the framework is importable as `machinome`
- **AND** its command is available as `machinome`

#### Scenario: A reader follows the source link

- **WHEN** current package metadata or documentation names the source
  repository
- **THEN** it points to `github.com/machinome/machinome`

### Requirement: Version 0.7 records the rename lineage

The first Machinome release SHALL be version 0.7.0 and SHALL state that it is
the direct continuation of solid-node 0.6.0 with the repository's complete Git
history. Its changelog, release note and migration guidance SHALL explain the
reason for the name change and map old distribution, import, command,
configuration, viewer and mechanics names to their Machinome replacements.
A later 0.7.x release SHALL keep that material and add its own changelog
entry, `HISTORY.rst` entry and release-note section above it.

Historical ADRs, archived changes and release records SHALL retain the names
that were true when they were written. Current synthesis and indexes SHALL
make the transition discoverable.

#### Scenario: A 0.6 user reads the 0.7 release material

- **WHEN** the user looks for the next release after solid-node 0.6.0
- **THEN** the material identifies Machinome 0.7.0 as that release and gives
  the complete migration map

#### Scenario: A 0.7.0 user reads the 0.7.1 release material

- **WHEN** the user looks for what changed after Machinome 0.7.0
- **THEN** the changelog's 0.7.1 entry sits above the 0.7.0 entry, and the
  rename and migration material of 0.7.0 is unchanged beneath it

#### Scenario: A reader opens a historical decision

- **WHEN** an ADR predating 0.7 discusses solid-node
- **THEN** its historical wording remains intact and current architecture
  material identifies it as a decision inherited by Machinome

### Requirement: The renamed runtime is a clean break

Machinome 0.7 SHALL NOT install a `solid_node` import package or a `solid`
console alias. It SHALL read project configuration from `[tool.machinome]` and
runtime settings from `MACHINOME_*` names. When it can identify a former
`[tool.solid-node]` table or former environment name, it SHALL fail with a
migration message rather than silently ignoring configuration or running with
different defaults.

#### Scenario: A project uses current configuration

- **WHEN** a project declares models under `[tool.machinome]`
- **THEN** `machinome models`, `machinome build --all`, and `machinome test
  --all` resolve those models

#### Scenario: A project retains the former table

- **WHEN** a project contains `[tool.solid-node]` and no `[tool.machinome]`
- **THEN** the command fails naming the table and its `[tool.machinome]`
  replacement

#### Scenario: A caller imports the former package

- **WHEN** only Machinome 0.7 is installed and a caller imports `solid_node`
- **THEN** no compatibility package supplied by Machinome satisfies that import

### Requirement: Extras select independent Machinome products

The distribution SHALL expose `viewer`, `mechanics`, `skills`, `movie` and
`studio` extras that select `machinome-viewer`, `machinome-mechanics`,
`machinome-skills`, `machinome-movie` and `machinome-studio` respectively.
The default framework installation SHALL depend on none of them.
`machinome-mechanics` is a distribution of the repository, at
`packages/machinome-mechanics/`, whose package `machinome.mechanics` the
framework never imports, numbered with the framework since Machinome
0.9.0; the `mechanics` extra SHALL require it with the compatible-release
pin `~=<version>`, the version being the framework's own. `machinome-viewer` is a
distribution of the repository, at `packages/machinome-viewer/`, numbered with
the framework, whose package `machinome.viewer.web` is the web provider of the
framework's seam of viewers, `machinome.viewer`, which imports it at that
address and runs it in the framework's own process. `machinome-skills` is a distribution of the repository, at
`packages/machinome-skills/`, whose package `machinome.skills` the framework
never imports; the `skills` extra SHALL require it with the compatible-release
pin `~=<version>`, the version being the framework's own. `machinome-movie` is
a distribution of the repository, at `packages/machinome-movie/`, whose
package `machinome.movie` the framework never imports; the `movie` extra
SHALL require it with the compatible-release pin `~=<version>`, the version
being the framework's own. `machinome-studio` is a distribution of the
repository, at `packages/machinome-studio/`, whose package `machinome.studio`
the framework never imports; the `studio` extra SHALL require it with the
compatible-release pin `~=<version>`, the version being the framework's own.
Current release material SHALL NOT state that the `studio` extra cannot
resolve, and the status page SHALL NOT state that no index serves
`machinome-studio` once the release that includes it is recorded.

The `viewer` extra and the `web-snapshot` extra SHALL require the viewer of
the framework's own release with the compatible-release pin the set's
distributions state between each other, `machinome-viewer~=<version>` and
`machinome-viewer[snapshot]~=<version>`, and the matching viewer version the
manual declares in its release facts SHALL be that version, so a release that
moves the set moves both pins with it or fails naming the extra left behind.
The pin states what the extra installs, not what a document needs: the
framework SHALL keep reading the installed viewer's own report for what it
renders, and current upgrade material SHALL keep stating which older viewers
read the documents the release exports.

#### Scenario: A user installs the viewer extra

- **WHEN** `pip install "machinome[viewer]"` resolves from published packages
- **THEN** the `machinome-viewer` distribution of the repository, released
  with the framework, is installed beside it

#### Scenario: A user upgrades the framework with the viewer extra

- **WHEN** an installation holding an older viewer runs
  `pip install -U "machinome[viewer]"` against published packages
- **THEN** the viewer is upgraded to the release of the framework it is
  installed beside

#### Scenario: The floor and the declared matching viewer agree

- **WHEN** the release facts declare the matching viewer version
- **THEN** it is the framework's version, the `viewer` and `web-snapshot`
  extras each pin `~=` exactly that version, and a test fails naming the
  extra whose pin differs

#### Scenario: The extras keep the Machinome name under a version floor

- **WHEN** the `viewer`, `mechanics`, `skills`, `movie` or `studio` extra
  states its one requirement with an extras bracket or a version floor
- **THEN** that requirement's name is still `machinome-viewer`,
  `machinome-mechanics`, `machinome-skills`, `machinome-movie` or
  `machinome-studio` respectively, and the identity check reads the name, so
  a floor neither breaks it nor hides a renamed product

#### Scenario: A user installs the mechanics extra

- **WHEN** `pip install "machinome[mechanics]"` resolves from published
  packages
- **THEN** the `machinome-mechanics` distribution of the repository is
  installed, its helpers imported from `machinome.mechanics`, without the
  framework importing or re-exporting them

#### Scenario: A user installs the skills extra

- **WHEN** `pip install "machinome[skills]"` resolves the framework's
  distributions
- **THEN** the `machinome-skills` distribution of the repository, numbered
  with the framework, is installed, and `machinome skills` is a command of
  `machinome`, without the framework importing `machinome.skills`

#### Scenario: A user installs the movie extra

- **WHEN** `pip install "machinome[movie]"` resolves the framework's
  distributions
- **THEN** the `machinome-movie` distribution of the repository, numbered with
  the framework, is installed with the viewer it requires, and `machinome
  movie` is a command of `machinome`, without the framework importing
  `machinome.movie`

#### Scenario: A user installs the studio extra

- **WHEN** `pip install "machinome[studio]"` resolves the framework's
  distributions
- **THEN** the `machinome-studio` distribution of the repository, numbered
  with the framework, is installed with the viewer and its capture, and
  `machinome studio` is a command of `machinome`, without the framework
  importing `machinome.studio`

#### Scenario: The framework reaches the viewer through its seam

- **WHEN** `pip install "machinome[viewer]"` has installed the viewer and a
  command of the framework serves, photographs or embeds through it
- **THEN** the viewer is imported at `machinome.viewer.web` through the seam,
  no entry point is read and no viewer program is run

#### Scenario: The mechanics extra pins the framework's release

- **WHEN** the framework's `mechanics` extra and the manifest of
  `machinome-mechanics` are read
- **THEN** the extra is `machinome-mechanics~=<version>` and the package
  requires `machinome~=<version>`, the version being `current_version` of
  the root's `.bumpversion.cfg`, and the release-records test fails naming
  either if it is a floor or another version

#### Scenario: The status page records the studio as released

- **WHEN** the release that includes `machinome-studio` is recorded, its
  changelog section dated
- **THEN** the status page states the studio's experimental standing and
  says nothing of an index that does not serve it

### Requirement: The framework is the package directory `packages/machinome` of a monorepo

The repository `machinome/machinome` SHALL be a monorepo whose
distributions each live in a directory under `packages/` named as the
distribution: the framework, the distribution `machinome`, SHALL live at
`packages/machinome/`, with its import package, tests, manual,
architecture synthesis, decision records, OpenSpec records and working
record, and any other directory under `packages/` SHALL be a sibling
distribution of the same repository. Paths named in the framework's specs,
decision records and manual SHALL be read relative to `packages/machinome/`
unless they name the repository root.

The framework's extension packages, today the engines `machinome-engine-brep`
and `machinome-engine-mesh` and the node packages `machinome-node-cadquery`,
`machinome-node-build123d`, `machinome-node-step`, `machinome-node-molejo`,
`machinome-node-openscad`, `machinome-node-solid2`, `machinome-node-jscad`,
`machinome-node-stl`, `machinome-node-freecad` and `machinome-node-blender`,
and the OpenSCAD viewer
`machinome-viewer-openscad`, a provider of the framework's seam of viewers,
SHALL each be such a sibling, holding only its
manifest `pyproject.toml`, a `README.md` that names its install line and the
licence, the relative symbolic links `LICENSE` and `LICENSES` to the root's,
and its namespace portion at its address under `machinome/`, with no
`__init__.py` at the levels the framework's import package defines; a portion
that is a package directory, `machinome/node/openscad/`,
`machinome/node/freecad/`, `machinome/node/blender/` or
`machinome/viewer/openscad/`, holds its own
`__init__.py` at its address, below
those levels, and its manifest's package search names that package. Its specs,
tests, decision records and manual pages SHALL be the framework's, those of a
package that joined the repository from a repository of its own
(`machinome-node-freecad`) included.

A product that joined the repository from a repository of its own and is not
an extension package, today the mechanics helpers `machinome-mechanics` and
the browser viewer `machinome-viewer` and the skills package
`machinome-skills`, SHALL keep its record in its
directory: `packages/machinome-mechanics/` SHALL hold its manifest
`pyproject.toml`, a `README.md` that names its install line and the licence,
its `CHANGELOG.md`, its `MANIFEST.in` and `.gitignore`, the relative symbolic
links `LICENSE` and `LICENSES` to the root's, its package directory
`machinome/mechanics/` with its own `__init__.py` and none at `machinome/`, its
`tests/`, its `openspec/` (its specs and archived changes) and its
`workflow/`; `packages/machinome-viewer/` SHALL hold the same entries, its
package directory `machinome/viewer/web/` with its own `__init__.py`, none at
`machinome/` nor at `machinome/viewer/`, and the widget inside it, its
`scripts/`, and in its `workflow/` its own decision log `workflow/adrs/`;
`packages/machinome-skills/` SHALL hold its manifest `pyproject.toml`, a
`README.md` that names its install line and the licence, its `MANIFEST.in`
and `.gitignore`, the links `LICENSE` and `LICENSES`, its package directory
`machinome/skills/` with its own `__init__.py` and none at `machinome/`, its
`tests/` and its `workflow/`, its specification being the framework's
`skills-distribution` and its history the set's. Their manual pages SHALL be
the framework's manual's.

Every distribution of the set SHALL carry one
version, the set's, which `current_version` of the root's `.bumpversion.cfg`
declares, `machinome-viewer` included, whose Python package's
`__version__`, widget's `package.json` and entry in the root's npm lock SHALL
state it too, and every requirement between two of them SHALL be
the compatible-release pin `~=<version>`, in both directions, between the
framework and an extension package and between two extension packages alike
(`machinome-node-step` requires `machinome-node-cadquery`, and
`machinome-node-solid2` and `machinome-viewer-openscad` require
`machinome-node-openscad`).
`machinome-mechanics` is numbered with the set since Machinome 0.9.0, its
0.1.0, released on its own, being history, and the manual SHALL state no
version of its own for it. The version
SHALL be bumped by the root `Makefile`'s `make bump` from that
configuration, which names every manifest's version, every pin between the
distributions of the set and the files that restate the set's version, the
viewer's `__init__.py` and its widget's `package.json` among them; the
root's npm lock SHALL be brought to it by npm and `uv.lock` by uv.

The repository root SHALL hold the repository's record and tooling and no
distribution of its own: the licence texts (`LICENSE`, `LICENSES/`), the
contributor guide (`CONTRIBUTING.rst`), the AI-use statement (`AI-USE.md`),
the history (`HISTORY.rst`), `README.md`, which links every directory under
`packages/`, `context7.json`, the CI workflow under `.github/workflows/`,
`.bumpversion.cfg`, the `Makefile` of the repository's steps,
`scripts/check-dist`, the record of the campaigns that
span packages under `workflow/`, a `pyproject.toml` that declares a uv
workspace whose members are `packages/*`, naming every member as a workspace
source, with its `uv.lock`, and no `[project]` table, and a private
`package.json` that declares an npm workspace whose members are the
repository's JavaScript projects, today the viewer's widget, with the one
`package-lock.json` of the repository and no package of its own, its
`node_modules/` ignored. The workspace SHALL
install every member editable in compat mode, set at the root, and its
default `dev` group SHALL install the framework's `dev` extra. The CI SHALL
install the set from the lock with `uv sync --locked`.

The licence SHALL be stated once, at the root. The framework's directory
SHALL reach `LICENSE`, `LICENSES`, `HISTORY.rst`, `CONTRIBUTING.rst` and
`AI-USE.md` through relative symbolic links to the root's files, and the
framework's sdist and wheel SHALL carry them as regular files with the
root's contents, so the archives a release builds are the archives it
built before the layout.

`scripts/check-dist` SHALL build the sdist and the wheel of every member of
the workspace outside the repository, check them with `twine check
--strict`, install the wheels into a throwaway environment outside the
repository, an extension package through the framework's extra that
installs it and `machinome-mechanics`, `machinome-viewer` and
`machinome-skills` from their own
wheels, import and smoke each there, an engine through the framework's
seam that resolves it, a node package through its address and a viewer
through the framework's seam of viewers, rendering one
part on its kernel where its external program is available and building it as
far as the program allows where it is not, and upload nothing; the viewer's
source distribution builds its bundle with npm, which the script SHALL require
on the PATH before it builds; the CI SHALL run it through `make check` in a
`dist` job after its `test` and `docs` jobs, with Node installed.

#### Scenario: A contributor clones the repository

- **WHEN** a contributor clones `github.com/machinome/machinome`
- **THEN** the framework's `pyproject.toml`, `machinome/`, `tests/`,
  `docs/` and `openspec/` are under `packages/machinome/`, the engines'
  distributions under `packages/machinome-engine-brep/` and
  `packages/machinome-engine-mesh/`, the node packages' under
  `packages/machinome-node-cadquery/`, `-build123d/`, `-step/`, `-molejo/`,
  `-openscad/`, `-solid2/`, `-jscad/`, `-stl/`, `-freecad/` and `-blender/`,
  the mechanics helpers' with their tests and records under
  `packages/machinome-mechanics/`, the browser viewer's with its widget,
  tests and records under `packages/machinome-viewer/`, the skills package's
  with its tests and working record under `packages/machinome-skills/`, and
  the root holds the repository's record, the uv and npm workspace manifests
  and their locks, and none of the framework's sources

#### Scenario: The licence is reached from the package directory

- **WHEN** `packages/machinome/LICENSE`, `LICENSES`, `HISTORY.rst`,
  `CONTRIBUTING.rst` or `AI-USE.md` is read
- **THEN** it is a relative symbolic link resolving to the root's file of
  the same name, and the layout test fails naming the entry if it is a
  copy or resolves elsewhere

#### Scenario: An extension package carries only what distinguishes it

- **WHEN** the files of an extension package's directory are listed, ignored
  build leavings excepted
- **THEN** they are `pyproject.toml`, `README.md`, the links `LICENSE` and
  `LICENSES` to the root's, and the module at its address, such as
  `machinome/engine/brep.py` of `packages/machinome-engine-brep/` or
  `machinome/node/step.py` of `packages/machinome-node-step/`, or the package
  directory `machinome/node/openscad/` with its five modules for
  `packages/machinome-node-openscad/`, `machinome/node/freecad/` with its
  four modules for `packages/machinome-node-freecad/`, or
  `machinome/node/blender/` with its two modules, `__init__` and `worker`,
  for `packages/machinome-node-blender/`, and the layout test
  fails naming any other entry or an `__init__.py` other than that package's
  own

#### Scenario: Every sibling is an extension package of the table

- **WHEN** a directory `packages/machinome-<name>/` exists that neither the
  layout test's table of extension packages nor its table of products lists
- **THEN** the layout test fails naming the directory

#### Scenario: The set carries one version

- **WHEN** the manifests under `packages/` and the root's `.bumpversion.cfg`
  are read
- **THEN** every manifest's version equals
  `.bumpversion.cfg`'s `current_version`, the framework's and
  `machinome-mechanics`'s included, every
  requirement between two distributions of the set is `~=` that version,
  `.bumpversion.cfg` names every manifest, the
  viewer's `__init__.py`, its widget's `package.json` and the root npm lock's
  entry for it state the same version, and the framework's `setup.cfg` holds
  no version table

#### Scenario: The archives carry the licence

- **WHEN** `scripts/check-dist` builds the framework from
  `packages/machinome/` and each extension package from its directory
- **THEN** each sdist holds its linked entries as regular files whose
  bytes equal the root's, each wheel's metadata holds the licence texts
  under its `licenses/` directory, each installed distribution states
  `GPL-2.0-or-later OR CERN-OHL-S-2.0+`, and nothing is uploaded

#### Scenario: The extension packages are smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-engine-brep` and `machinome-engine-mesh`
  through the framework's `brep` and `mesh` extras from the built archives,
  resolves each provider through its seam, finds its file owned by its own
  distribution, runs one operation on its kernel, and finds its version
  equal to the framework's

#### Scenario: The node packages are smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-node-cadquery`, `machinome-node-build123d`,
  `machinome-node-step` and `machinome-node-molejo` through the framework's
  `cadquery`, `build123d`, `step` and `molejo` extras from the built
  archives, imports each module at its address, finds its file owned by its
  own distribution and its version equal to the framework's, and renders one
  part on its kernel whose volume the B-rep engine reads

#### Scenario: A developer syncs the workspace

- **WHEN** `uv sync` runs at the repository root
- **THEN** the framework and its extension packages are installed editable
  in compat mode from their directories, the framework with its `dev`
  extra, `machinome.engine.brep` resolves from
  `packages/machinome-engine-brep/`, `machinome.node.step` from
  `packages/machinome-node-step/`, `machinome.mechanics` from
  `packages/machinome-mechanics/`, `machinome.viewer.web` from
  `packages/machinome-viewer/`, `machinome.skills` from
  `packages/machinome-skills/`, and the suite runs from
  `packages/machinome/`

#### Scenario: The root manifest declares a distribution

- **WHEN** the root `pyproject.toml` gains a `[project]` table, or its
  workspace stops naming `packages/*`, or a directory under `packages/` is
  not one of its sources
- **THEN** the layout test fails naming the table or the directory

#### Scenario: The node packages over no B-rep engine are smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-node-openscad`, `machinome-node-solid2`,
  `machinome-node-jscad` and `machinome-node-stl` through the framework's
  `openscad`, `solid2`, `jscad` and `stl` extras from the built archives,
  imports each module at its address, finds the files it ships owned by its
  own distribution and its version equal to the framework's, renders an
  `OpenScadNode` and a `Solid2Node` part through OpenSCAD where the binary is
  on the PATH and writes their SCAD where it is not, renders an `StlNode`
  part, and constructs a `JScadNode` part, and finds no viewer module in the
  OpenSCAD node package's distribution

#### Scenario: The OpenSCAD viewer is smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-viewer-openscad` through the framework's
  `viewer-openscad` extra from the built archives, finds its one module
  `machinome/viewer/openscad/__init__.py` owned by its own distribution and
  its version and pins the framework's, resolves it through
  `machinome.viewer.viewer('openscad')` to that file with the seam's contract
  version and the operations `present` and `capture`, and draws a still of an
  `OpenScadNode` part through OpenSCAD where the binary is on the PATH and
  presents and withdraws its SCAD where it is not

#### Scenario: The FreeCAD node package is smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-node-freecad` through the framework's
  `freecad` extra from the built archives, imports `machinome.node.freecad`
  at its address, finds the four files it ships owned by its own distribution
  and its version equal to the framework's, declares a
  `FreeCADAssemblyNode` subclass over a synthetic fixture, and constructs and
  runs it to its enabled limit where `MACHINOME_FREECAD_ROOT` is set, and
  finds its construction refused naming `MACHINOME_FREECAD_ROOT` where it is
  not

#### Scenario: The Blender node package is smoked through the framework

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-node-blender` through the framework's
  `blender` extra from the built archives, imports `machinome.node.blender`
  at its address, finds the two files it ships owned by its own distribution
  and its version equal to the framework's, declares a `BlenderNode`
  subclass, and, where `blender` is on the PATH, has Blender write a box of
  2 × 3 × 4 mm and builds the part to a volume of 24 mm³, and, where it is
  not, constructs the part and finds its build refused naming `blender` and
  `PATH`

#### Scenario: A product keeps its record in its directory

- **WHEN** the entries of `packages/machinome-mechanics/` are listed, ignored
  build leavings excepted
- **THEN** they are `pyproject.toml`, `README.md`, `CHANGELOG.md`,
  `MANIFEST.in`, `.gitignore`, the links `LICENSE` and `LICENSES` to the
  root's, `machinome/` holding the package directory `mechanics/` with its own
  `__init__.py`, `tests/`, `openspec/` and `workflow/`, its manifest states
  `GPL-2.0-or-later OR CERN-OHL-S-2.0+` and the root's licence files, and the
  layout test fails naming any other entry or an `__init__.py` at
  `machinome/`

#### Scenario: The mechanics helpers are numbered with the set

- **WHEN** the manifest of `machinome-mechanics`, the framework's
  `mechanics` extra, `.bumpversion.cfg` and the manual's release facts are
  read
- **THEN** the manifest's version is `current_version`, the extra and the
  package's requirement on the framework are `~=` that version,
  `.bumpversion.cfg` names the manifest in a version table and a pins
  table, and the release facts hold no `mechanics_version`

#### Scenario: The mechanics package is smoked from its wheel

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-mechanics` from its own wheel by path,
  imports `machinome.mechanics`, finds its ten modules owned by its own
  distribution inside the throwaway environment, its version the
  framework's, its requirement `machinome~=<version>` and the framework's
  `mechanics` extra pinning it `~=` that version, computes a pose numerically and a deferred expression from the
  framework's animation time, and finds its licence texts

#### Scenario: The viewer keeps its record in its directory

- **WHEN** the entries of `packages/machinome-viewer/` are listed, ignored
  build leavings excepted
- **THEN** they are `pyproject.toml`, `README.md`, `CHANGELOG.md`,
  `MANIFEST.in`, `.gitignore`, the links `LICENSE` and `LICENSES` to the
  root's, `machinome/` holding the package directory `viewer/web/` with its
  own `__init__.py` and the widget, `scripts/`, `tests/`, `openspec/` and
  `workflow/`, its manifest states `GPL-2.0-or-later OR CERN-OHL-S-2.0+` and
  the root's licence files, and the layout test fails naming any other entry
  or an `__init__.py` at `machinome/` or `machinome/viewer/`

#### Scenario: The npm workspace installs the widget at the root

- **WHEN** a contributor runs `npm ci` at the repository root
- **THEN** the dependencies of every member of the root `package.json`'s
  workspace are installed in the root's `node_modules/` from the root's
  `package-lock.json`, the one lockfile of the repository, and the widget's
  bundle builds with `npm run build` from the root or the widget's directory

#### Scenario: The viewer is smoked from its wheel

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-viewer` from its own wheel by path, imports
  its package, finds its ten modules and its built bundle owned by its own
  distribution inside the throwaway environment and no widget source, its
  version and its pin the framework's, the framework's `viewer` and
  `web-snapshot` extras pinning it, no entry point in the group
  `machinome.viewer`, the provider the seam resolves for `web` being its
  `__init__.py` with the seam's contract version and the operations
  `present`, `capture`, `serve` and `embed`, its report naming the installed
  bundle, the widget's API and document versions,
  a banner stating the version, the API, the set's licence expression and the
  repository, and its licence texts; the distribution declares no entry point
  in the group `console_scripts` and the environment holds no
  `machinome-viewer` executable; `machinome viewer`, `machinome viewer
  describe` and `python -m machinome.viewer.web describe` exit zero

#### Scenario: The skills package keeps its tests and working record

- **WHEN** the entries of `packages/machinome-skills/` are listed, ignored
  build leavings excepted
- **THEN** they are `pyproject.toml`, `README.md`, `MANIFEST.in`,
  `.gitignore`, the links `LICENSE` and `LICENSES` to the root's,
  `machinome/` holding the package directory `skills/` with its own
  `__init__.py`, `tests/` and `workflow/`, its manifest states
  `GPL-2.0-or-later OR CERN-OHL-S-2.0+` and the root's licence files, its
  version is the framework's, its requirement on the framework and the
  framework's `skills` extra are `~=` that version, `.bumpversion.cfg` names
  its manifest, and the layout test fails naming any other entry

#### Scenario: The skills package is smoked from its wheel

- **WHEN** `scripts/check-dist` installs the built wheels
- **THEN** it installs `machinome-skills` from its own wheel by path, imports
  `machinome.skills`, finds its modules, its registry and the two skills
  owned by its own distribution inside the throwaway environment, its version
  the framework's, its requirement `machinome~=<version>`, the framework's
  `skills` extra naming it and its entry `skills` in `machinome.commands`,
  runs `machinome skills install --tools agents,claude` into a new directory
  and reads the eight files back, each `SKILL.md` with the marker, and finds
  its licence texts

### Requirement: The films are a product of the set and a member of the npm workspace

The distribution `machinome-movie` SHALL be a product of the repository that
keeps its record in its directory: `packages/machinome-movie/` SHALL hold its
manifest `pyproject.toml`, a `README.md` that names its install lines and the
licence, its `CHANGELOG.md`, its `MANIFEST.in` and `.gitignore`, the relative
symbolic links `LICENSE` and `LICENSES` to the root's, its package directory
`machinome/movie/` with its own `__init__.py` and none at `machinome/`, its
`tests/`, its `openspec/`, its `workflow/` (its decision log under
`workflow/adrs/`) and its `experiments/`. Its manual pages SHALL be the
framework's manual's.

It SHALL carry the framework's version and require the framework and the
browser viewer with the compatible-release pin `~=<version>`; the root's
`.bumpversion.cfg` SHALL name its manifest's version, its pins and the version
of its JavaScript directory's `package.json`, and the release records SHALL
hold that `package.json`, its own lock and the root lock's entry for it to the
set's version.

Its JavaScript directory, `packages/machinome-movie/machinome/movie/js/`,
SHALL be the second member of the root's npm workspace, after the viewer's
widget, under the name `@machinome/movie`, private. The root SHALL hold an
`.npmrc` that installs each member's direct dependencies in that member's own
`node_modules`, and one `package-lock.json`, and the movie's directory SHALL
keep a `package-lock.json` of its own, from which an installed copy installs
its dependencies; both locks SHALL list exactly the dependencies and versions
its `package.json` declares. No `node_modules` SHALL be tracked.

`scripts/check-dist` SHALL install the movie's wheel by its path, find its
files, its version, its pins, the extra's requirement in the framework's
metadata and its entry point in `machinome.commands`, run `machinome movie
setup` in the throwaway environment, run one verb of the Node side, and remove
the Node dependencies with `machinome movie setup --remove`; it SHALL refuse
before building when the movie is a member and Node or npm is not on the PATH.

#### Scenario: The movie's directory holds its package and its record

- **WHEN** the entries of `packages/machinome-movie/` are listed, ignored
  leavings excepted
- **THEN** they are those named above, `LICENSE` and `LICENSES` link the
  root's, `machinome/movie/__init__.py` is a file and `machinome/__init__.py`
  is absent, and the layout test fails naming any other entry

#### Scenario: The workspace installs the movie's packages beside it

- **WHEN** `npm ci` runs at the repository root
- **THEN** the viewer's widget and the movie's directory are both installed,
  the movie's direct dependencies in
  `packages/machinome-movie/machinome/movie/js/node_modules/`, and the
  viewer's resolutions are those its own join locked

#### Scenario: The movie's two locks agree with its manifest

- **WHEN** the movie's `package.json` gains a dependency, or changes one's
  version, and only one lock is regenerated
- **THEN** a test fails naming the lock that disagrees and the dependency

#### Scenario: The wheel is smoked as a user installs it

- **WHEN** `scripts/check-dist` installs the movie's wheel beside the
  framework's and the viewer's
- **THEN** `machinome movie review` refuses naming `machinome movie setup`,
  `machinome movie setup` installs the Node dependencies into the installed
  package's `js/node_modules`, the same verb then reaches Node, and `setup
  --remove` leaves no `node_modules` behind

### Requirement: The studio is a product of the set and the third member of the npm workspace

The distribution `machinome-studio` SHALL be a product of the repository that
keeps its record in its directory: `packages/machinome-studio/` SHALL hold its
manifest `pyproject.toml`, a `README.md` that names its install lines and the
licence, its `CHANGELOG.md`, its `MANIFEST.in` and `.gitignore`, the relative
symbolic links `LICENSE` and `LICENSES` to the root's, its package directory
`machinome/studio/` with its own `__init__.py` and none at `machinome/`, its
`scripts/`, its `tests/`, its `openspec/` and its `workflow/` (its decision
log under `workflow/adrs/`, its architecture overview, design reference,
product records and spikes). Its manual pages SHALL be the framework's
manual's. No module or alias of its former package name `floor` SHALL be
shipped.

It SHALL carry the framework's version and require the framework and the
browser viewer with its capture with the compatible-release pin
`~=<version>`; the root's `.bumpversion.cfg` SHALL name its manifest's
version, its pins and the version of its frontend's `package.json`, and the
release records SHALL hold that `package.json` and the root lock's entry for
it to the set's version.

Its frontend, `packages/machinome-studio/machinome/studio/frontend/`, SHALL be
the third member of the root's npm workspace, after the viewer's widget and
the movie's directory, under the name `@machinome/studio`, private, with no
lockfile of its own; the root lock SHALL hold its resolutions, installed in
its own `node_modules`. Its built browser surface,
`packages/machinome-studio/machinome/studio/static/`, SHALL NOT be tracked.

`scripts/check-dist` SHALL install the studio's wheel by its path, find its
modules, its built surface and its skills owned by its distribution inside the
throwaway environment and no frontend source, its version, its pins, the
extra's requirement in the framework's metadata and its entry point in
`machinome.commands`, load both of its profiles from the installed package,
start `machinome studio` on a scratch catalogue and read its hub's page, and
stop it; it SHALL refuse before building when the studio is a member and npm
is not on the PATH.

#### Scenario: The studio's directory holds its package and its record

- **WHEN** the entries of `packages/machinome-studio/` are listed, ignored
  leavings excepted
- **THEN** they are those named above, `LICENSE` and `LICENSES` link the
  root's, `machinome/studio/__init__.py` is a file and `machinome/__init__.py`
  is absent, its manifest states `GPL-2.0-or-later OR CERN-OHL-S-2.0+`, and
  the layout test fails naming any other entry

#### Scenario: The workspace installs the studio's frontend beside it

- **WHEN** `npm ci` runs at the repository root
- **THEN** the studio's frontend is installed with its direct dependencies in
  its own `node_modules`, the widget's and the movie's resolutions are those
  their joins locked, and the frontend builds its surface from the root

#### Scenario: The frontend keeps no lock of its own

- **WHEN** the tracked files are listed
- **THEN** no `package-lock.json` is under the studio's directory, and the
  layout test fails naming one that is

#### Scenario: The studio's wheel is smoked as a maker installs it

- **WHEN** `scripts/check-dist` installs the studio's wheel beside the
  framework's and the viewer's
- **THEN** both profiles load from the installed package, the builder's
  skills including `machinome-simulate`, `machinome studio` prints its
  address, its hub answers with the studio's page, and the process is stopped

