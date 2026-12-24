# Changelog

All notable changes to Machinome Studio, numbered with Machinome. Work
after a release is recorded as it lands, in one `Unreleased` section above
that release's section.

## Unreleased

- The API skill the agents read teaches a figure that bends: `FigureNode`
  and `Bone` from `machinome.node.blender`, a person beside the machine
  whose parts hang on one skeleton of a Blender file, turned in the
  figure's own `simulate()` and measured in a test by a bone's `mesh`, what
  its file must hold, document 18 and viewer API 38.
- The API skill the agents read teaches a surface's coat and sheen,
  `coat_weight`, `coat_roughness`, `sheen_weight`, `sheen_roughness` and
  `sheen_tint`, format 17 and viewer API 36, and the surface a
  `BlenderNode` part shows from its file with nothing written: what is
  read, what takes the file's place, and what the build says on the logger
  `node.blender` when a file holds what a part cannot show.
- The API skill the agents read teaches a part's material and surface:
  `Material`, `SurfaceMaterial` and `Color` from `machinome.material`,
  declared on a part class, the look a part shows, a look chosen by state
  with `when` over two `Color`s, format 16 and viewer API 35. It names a
  colour written as a string, `when` over two strings and the
  `machinome.production.material` import path only as deprecated.
- The API skill the agents read teaches `when(condition, something,
  otherwise)` from `machinome.math`, the framework's choice between two
  values or two colours by state, with its limits: Python computes both
  values where the framework runs a model on numbers, and in a running law,
  a `Follow` envelope or a clocked bound a value that itself jumps is
  refused. It names `color_when` only as deprecated.
- **Correction.** An agent running on Claude Code holds its profile prompt
  from its first turn. The session was told to read the prompt from a file
  outside the project, which none of its tools can open, so every agent of
  both profiles worked without the conduct its prompt states. The prompt's
  text now travels in the session's instructions, as it does on OpenCode
  and Codex.

## 0.9.0 — 31 October 2026

The first release of Machinome Studio, released with Machinome 0.9.0 and
numbered with it. It was developed in a repository of its own, where it
stood at 0.1.0 and was never published.

Machinome Studio, numbered with Machinome, runs against the framework and
the browser viewer of its own release, on Linux, with Claude Code, OpenCode
or qualified Codex as the agent backend.

### Joined to the Machinome repository

- Machinome Studio is part of the Machinome repository,
  <https://github.com/machinome/machinome>, at `packages/machinome-studio/`,
  with its history. Its Python package is `machinome.studio` (formerly
  `floor`), a portion of the `machinome` package, and its command is
  `machinome studio`; the `machinome-studio` command is gone, `python -m
  machinome.studio` serves the hub without agents, and the configuration
  file, its keys and the project's `[tool.machinome-studio]` table are
  unchanged. It is numbered with Machinome, installed by
  `pip install "machinome[studio]"`, and licensed as every package of the
  repository, GPL-2.0-or-later or CERN-OHL-S-2.0-or-later, at the
  recipient's choice. Its manual is part of Machinome's,
  <https://machinome.readthedocs.io>. Its frontend builds from the
  repository's npm workspace and its wheel carries the built surface, the
  profiles and the skills.
- The profiles' agents may load `machinome-simulate`, the skills package's
  skill for reconstructing an existing design; the builder, the designer
  and the machinist allowlist it.
- The `machinome_test` tool takes `engine` (`brep` or `mesh`), the
  framework's flags since 0.8, in place of `kernel`; the two skills import
  each node name from its module.
- **The browser surface carries its third-party notices.** The frontend's
  build writes `THIRD-PARTY-NOTICES.txt` beside the built files, from the
  packages the bundle holds (react, three, monaco-editor and the rest):
  each name, version, licence and the licence text it ships. The minified
  files had carried none, the licence comments of their sources dropped by
  the build, while the MIT and Apache licences of those packages require
  their notice to accompany every copy. The framework's `CREDITS.md` names
  the file, and `scripts/check-dist` holds the wheel to it.
- **The identity's artwork is licensed with the set; the marks are stated
  once.** The wordmarks, symbols and favicons the studio carries are under
  the repository's licence like every file; Machinome, the linkage symbol
  and the Machinome wordmark are trademarks or registered trademarks of
  Poiesis Tecnologia da Informação LTDA, not part of that licence, and the
  repository's `TRADEMARKS.md` states what anyone may do with them without
  asking (refer to Machinome, show the unaltered marks in presentations,
  articles, courses, videos and websites) and what needs permission (one's
  own logo or product name, a commercial product). The former notice's term
  that a modified version carries its own name and marks lives there.

### What a maker gets

- **The command `machinome studio`**, a command of `machinome` wherever
  `pip install "machinome[studio]"` installed the studio, starting the same
  hub as `python -m machinome.studio.orchestrator`. A
  studio configuration file, TOML at
  `$XDG_CONFIG_HOME/machinome-studio/config.toml` or
  `$HOME/.config/machinome-studio/config.toml` (or the file
  `MACHINOME_STUDIO_CONFIG` names), supplies the project folder and the
  port once for all three ways of starting the hub; a command-line option
  still overrides it, and a malformed file refuses startup naming the file
  and the key. **Breaking:** a missing project folder, with no
  `--projects-dir` and no configuration file, now exits `1` with an
  `error:` line, as a failed prerequisite, instead of argparse's usage
  error `2`.
- **A project hub** over any folder of projects: one card per project with
  its profile, branch, last commit and a preview of its model; folders of
  projects and multi-model projects entered in place; directories that
  cannot be opened listed with the reason; the agent backends found on the
  machine. A project is created with a name and a profile, from the
  framework's scaffold, as its own Git repository, and opened in the same
  action.
- **The Machinome identity**: the wordmark with its `Studio` qualifier in
  the title bar of the hub and of every workspace, the white Machinome
  symbol on a black plate as the tab's favicon, Space Grotesk for the interface and IBM Plex Mono for code,
  paths and values.
- **A project workspace**: a conversation with the agent who speaks for
  the team; the model in the framework's browser viewer, updated part by
  part as the source changes, with the viewer's own assembly navigator; the
  project's Git-visible files in an editor with revision-checked saves;
  each agent's activity, with its runtime changeable while idle; and the
  distinct printed pieces of the last build on a fixed virtual bed,
  downloadable as one STL per piece with printing instructions.
- **Two profiles**: `openspec-builder`, the shop default, one agent —
  OpenSpec Builder — working directly with the maker and keeping the
  project's design in an OpenSpec record it owns; and `fordesmac`, a
  foreman who speaks with the maker and assigns a designer, a machinist
  and a librarian one increment at a time. **Breaking:** a project
  declaring no profile now opens under `openspec-builder` instead of
  `fordesmac`, and a project declaring the former `builder` or `openspec`
  name is refused, naming its `pyproject.toml` and the value, until its
  declaration names `openspec-builder`; the studio ships no alias and no
  migration path for either old name.
- **Correction:** the Agents area's Session panel reported every profile
  as `delegated`; it now reads the profile's own work mode (`direct` for
  `openspec-builder`, `delegated` for `fordesmac`).
- **Three backends, chosen per agent by the project**: Claude Code,
  OpenCode and qualified Codex, each agent replacing its native tools with the studio's bounded
  operations rooted at the project, holding exactly the capabilities its
  profile declares, and loading the skills its profile allows.
- **Scoped Codex sessions** with a separate Studio login, concurrent
  projects, image tools, active steering and context-preserving recovery
  and idle model changes. Unsupported runtimes fail closed; native tool
  execution is not enabled to make a session work.
- **Project-owned configuration**: the `[tool.machinome-studio]` table
  selects the profile and, per agent, backend, provider, model and
  reasoning level; the studio writes it on creation and on request, and
  touches nothing else.
- **Sessions that keep nothing**: several projects open at once, each
  isolated; a session ends with everything it held, and the project's
  repository is the record.
- **A manual**, part of Machinome's, whose facts are held to the
  package.
