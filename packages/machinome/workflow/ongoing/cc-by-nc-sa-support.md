# CC BY-NC-SA support: a binary the viewer runs

Plan, provisional. Written 15 December 2026 from the workspace conversation
of 14 and 15 December, and revised later that day when the pilot made the
bundle one file that the viewer runs (see "The boundary") and when the
format of that file was discussed (see "The `.mach` file"), in which the pilot assessed how a project whose design
is under CC BY-NC-SA is released without its source, and settled the
arrangement below. Working record, not a promise: nothing here is ratified,
no ADR is accepted by it, no interface below is designed, and a baseline
spec or an accepted ADR outranks every sentence. It spans the framework, the
viewer and one new package, so it is kept here and not in one package's
record.

It does not claim legal advice. The licence readings are the agent's, from
the licence texts and the FSF's published positions, and are marked as such.

## Where this comes from

The Foundry licensing policy (workspace `docs/foundry-licensing-policy.md`),
as the pilot updated it on 13 December 2026, releases a project whose design
is under CC BY-NC-SA as its interactive simulation only: CC does not require
source, and the pilot holds the copyright of the simulation, so the Python
source stays private and what is published is a **binary**.

**The originating project is the Curta** (`Calculators/Curta-Type-I-3x`,
CC BY-NC-SA 4.0, a private repository). The Enigma is under the same kind of
licence and is held by the policy. The Curta is the evidence for every item
below, and the project each change is validated in.

The pilot's requirement, in their words: "I need a clear boundary of what a
'binary' is, and this binary will be executed by the viewer, which is GPL
and does not taint the binary it's executing."

## What the pilot settled

Each line is the pilot's decision in that conversation. The reasons beside
them are the agent's summary.

| Date | Decision |
|---|---|
| 14 Dec | The document is object code of the model's Python, and the app is to be released the same way: compiled, without its source. |
| 14 Dec | An app stays a TSX app. Declaring the panel in the model was proposed and refused ("No, that's terrible... I want a tsx app"). |
| 14 Dec | The app and the viewer talk by messages. The app asks for each pose; the viewer does not draw a motion on the app's behalf. The pilot's criterion was the simpler and more flexible interface for the app. |
| 15 Dec | The small client an app uses to send those messages is under the LGPL. |
| 15 Dec | The client lives inside the machinome repository, as its own package with its own licence file. |
| 15 Dec | The client ships as its own file, with its source, and the app loads it when the page runs. First said of a file beside the app; since the bundle became one file, the client is beside the viewer, which gives it to the app's frame. |
| 15 Dec | The document keeps its informative content by default ("it's a good thing that this information is all there"). The builder gets an option that makes a binary lean for the viewer, used when publishing a model, outside the studio. |
| 15 Dec | The first three changes of the list below are good. |
| 15 Dec | **The bundle is one entity.** The document, the meshes and the app are one box that behaves as one thing: "HTML loads viewer and gives bundle as parameter. viewer loads everything." The pilot named the ideal form: a `.gz`, "or even a .mach (machinome extension) which is a gzipped bundle". |
| 15 Dec | The LGPL client is kept in that arrangement. |
| 15 Dec | Both ways of loading the viewer stay, the script call `MachinomeViewer.mount` and the attribute on an element. The attribute is named `data-machinome-bundle` ("lock data-machinome-bundle"). |
| 15 Dec | The interface an app has to the client is locked as drawn in "The client's interface" below ("Good, lock it"), one set of calls for all three kinds of model included. The agent had presented its names as placeholders. |
| 15 Dec | The extension stays `.mach` ("Good"), on the rules in "The `.mach` file" below. |
| 15 Dec | The format is to be designed with care, because it must be able to grow: "I'm proposing a standard for files that describe machines, this is big!" It gives "easy extraction of some metadata, like license, copyright notes and source URL, and also the protocol version". |
| 15 Dec | The record's `requires` list is kept ("good, keep it"). |
| 15 Dec | A `.mach` may carry the whole source, so that the studio can open it. It carries no `.git`: the record points to the repository and the revision ("let's have source and not .git"). |
| 15 Dec | The container is a zip ("container: accept zip"), as the agent proposed it: the record is its first entry, stored uncompressed. |
| 15 Dec | The record's fields and names are as proposed in "The record" below ("Good"). |
| 15 Dec | The record's `version` follows machinome's release version until machinome reaches 1.0. |
| 15 Dec | Of the Curta's four models, the event-driven one is published ("the event driven one"). |
| 15 Dec | The messages are to support everything an app does ("I want the messaging system to support everything"). Whether the in-page way is then retired is not decided ("I'm not sure"). |
| 15 Dec | The licence's text is copied into the file ("ok, copy the license"), the Curta's included, though CC BY-NC-SA 4.0 would accept a link in its place. |
| 16 Dec | The record's facts are declared in the model, not in `pyproject.toml`: a `Copyright` instance is assigned to the root node, and one may be assigned to parts, so that parts of a project carry another author's ("a Copyright class that needs to be assigned to the root node"). One instance handles copyright, licence and credits. The name `Copyright` is kept ("keep Copyright"). |
| 16 Dec | Nothing is written per part: the export collects each distinct `Copyright` of the tree once and writes the record's list; the document does not change ("accept your take"). |
| 16 Dec | The licence of the whole is declared on the root's `Copyright`, never worked out from the parts ("things need to be explicitly declared"). The export adds only the licences of the packages it bundles into the app. |
| 16 Dec | The export writes `CREDITS` from the `Copyright` instances, one block each; each licence text is copied from a file an instance names; no `NOTICE` is built ("Good, I like the derivation"). This replaces the agent's rule of 15 December that a notice is copied and never composed. |
| 16 Dec | A copyright line covers only its holder's contribution ("Is the copyright really mine? Because half of it is Wu's"). In `CREDITS` the title carries only the licence of the whole, each block says what its holder made, and a copyright line is written only when the holder supplied one ("Good"). |
| 16 Dec | The interface of `Copyright(...)` is as drawn in "The `Copyright` declaration" below, and the record gains `covers`, `note` and the root's `author` as optional fields ("Good, accept"). |
| 16 Dec | A `Copyright` on a node says whose work the node puts into the published machine, never whose the class's Python text is; no kind of node is forbidden one; two instances on one class are refused ("good!"). |
| 16 Dec | The list of changes is the six in "The changes" below, in that order: the lean export, the `Copyright` declaration, the export writing a `.mach` and the viewer loading it, the viewer answering an app by messages, the message client, the viewer starting a bundle's app in a frame ("1 - accept"). |
| 16 Dec | Writing the source into the file and the studio opening a `.mach` are deferred, out of this campaign ("agree on defer"). |
| 16 Dec | The mechanistic run by messages is not deferred: the same app must control the mechanistic and the event-driven machine with the same messages, and this is proven before the rest is built ("I can't implement the whole thing and then find out the message system breaks the one shared app premise"). The agent had proposed deferring it; refused ("this path is not good"). |
| 16 Dec | The same calls in the app are enough; the messages underneath need not be the same for the two modes ("I don't need the messages in the wire to be the same"). |

Not settled, and not to be read as settled: whether messages become the only
way an app reaches the viewer, or stand beside today's in-page way. The
pilot liked the messages and was unsure about keeping two ways. The agent's
take was one way. See "The in-page way" below.

## The boundary

The viewer is the runtime and the bundle is the one thing it runs.

```
index.html ──loads──► viewer (GPL)  ◄── parameter: curta.mach
                         │
                         │ 1. fetches and unpacks
                         ▼
        ┌─ curta.mach ── the binary · one file · project's licence ──┐
        │   document         meshes         app (compiled, + React)  │
        └──────┬───────────────┬───────────────────┬─────────────────┘
               │ 2. interprets as data             │ 3. starts it in a frame,
               ▼               ▼                   ▼    with the client
        ┌──────────────────────────┐        ┌─ frame ─────────────────────┐
        │ viewer: machine, picture │◄──5.──►│ app ──4. calls──► client    │
        └──────────────────────────┘ msgs   │                  (LGPL)     │
                                            └─────────────────────────────┘
```

| Piece | What it is | Licence | Source published |
|---|---|---|---|
| The bundle | One file: the document, the meshes, and the app compiled from TSX with React copied in. Object code of the model's Python and of the app, and a rendering of the design | The project's (CC BY-NC-SA for the Curta) | No |
| The client | A library the viewer gives to the app's frame; the app calls it, and it posts messages and keeps a copy of the answers | LGPL | Yes, beside it |
| The viewer | The program that reads the bundle, shows the machine and starts the app | `GPL-2.0-or-later OR CERN-OHL-S-2.0+`, unchanged, no exception | Yes |

The agent's reading of why this holds:

- **The document and meshes are data.** A program that interprets data does
  not put its licence on the data (the FSF's interpreter position).
- **An app in the viewer's own page is not separate.** Today the viewer's
  bundler copies the viewer's helper into each app, and the viewer runs the
  app inside its page and hands it its live handle. That is a plug-in
  combined with the viewer. The pilot is never in breach of their own
  licence, but a recipient who passes both on is bound by the viewer's GPL
  for the combination and cannot meet it without the app's source.
- **Started in a frame of its own, the app is a separate program.** A
  program that launches another and talks to it by messages stays separate
  from it, as a browser does with a page's script. What crosses is in the
  document's own terms: an input's name, a value, a layer's key, the bank.
  **This is the condition the arrangement rests on:** the viewer never runs
  the bundle's app in its own page.
- **The client is the one thing the app is linked with,** so its licence
  decides. Functions the viewer handed the app under the plain GPL would
  reach the app (the FSF's position on an interpreter's bindings). The LGPL
  allows a closed program to call the library provided the recipient can
  replace it (LGPL 2.1 section 6, LGPL 3 section 4). The client is not in
  the bundle at all: the app uses the copy the viewer ships.
- **The client could be dropped**, the app writing the messages itself. The
  pilot kept it. What it buys is that the messages stay private between the
  client and the viewer, which always ship together, so a published bundle
  depends on the client's functions and not on a message format.

An earlier drawing, the agent's, made the app the page and the viewer a
frame in it, with the model behind the viewer. The pilot set it aside: it
split the bundle in two, "against the nature of the bundle being the object
code".

What the one-file arrangement costs, as the agent sees it:

- **The app cannot draw over the picture.** It says where the picture goes
  and the viewer puts it there, over the app's frame. A panel can surround
  the picture; labels over it, Faze4's case, would be drawn by the viewer
  at the app's request.
- **One file downloads whole.** Any change means fetching all of it again,
  where today an unchanged mesh stays cached.
- **Unmeasured.** The spike below had the app outside and the viewer in the
  frame. The message path is the same in reverse; placing the picture by
  message is new.

The Curta's document, meshes and app packed as a gzipped tar are 13.3 MB,
from 39.4 MB. Browsers decompress gzip natively. The pilot has since
accepted a zip in its place; see "The `.mach` file".

The published folder:

```
index.html                names the bundle: data-machinome-bundle="curta.mach"
machinome-viewer.js       the viewer (GPL)
machinome-client.js       the client (LGPL), with its source
curta.mach                the binary
```

## The `.mach` file

Nothing of it is built. What the pilot settled is in the table above: the
extension, that the format must grow and give its metadata easily, the
`requires` list, the source inside without a `.git`, the zip, the record's
fields and names, and the version following machinome's release. The rest
of this section is the agent's, of 15 December 2026: the reasons, the rules
of growth, and what each notice file holds.

**The extension.** A web search found no established format that uses
`.mach`: one obscure listing ("MACH Script"), and Mach-O binaries carry no
extension. Of the alternatives looked at, `.mnm` is Autodesk Character
Studio's, `.mcn` has conflicting uses and `.mchn` is undescribed. The rules
it stays on:

- **One extension,** whether the file is lean, full or carries its source.
- **Never `.gz` or `.mach.gz`.** Servers and browsers treat `.gz` as a
  transfer encoding and differ on it.
- **The file says what it is inside,** in its record, and not by its name.
- **A media type** (such as `application/vnd.machinome.bundle`) can be
  registered later.

**An envelope and its contents, versioned apart.** The standard is the
envelope: how a `.mach` identifies itself, what it says about itself and how
it lists what it holds. The machine's description inside keeps its own
version (`machinome-export` 8 for the Curta today) and goes on changing
without breaking the envelope. The description (the formulas, the rules of
an event-driven machine) is the hard part of a standard and is still moving;
the envelope can be made stable first.

**The record.** The first entry of the file, `machine.json`, stored
uncompressed, with `format` as its first key so that the file is recognised
from its first bytes. The agent's proposal, which the pilot approved, filled
with the Curta's facts as its `CREDITS` states them. The version shown is an
example of a machinome release number, not a claim of which release writes
the first file:

```json
{
  "format": "mach",
  "version": "0.10.0",
  "title": "Curta Type I 3x",
  "license": "CC-BY-NC-SA-4.0 AND MIT",
  "copyright": ["Copyright (C) 2026 Luis Henrique Cassis Fagundes"],
  "homepage": "https://…",
  "repository": { "url": "https://…", "revision": "f2f429e…", "dirty": false },
  "derived_from": [
    {
      "title": "Curta Type I 3x",
      "author": "Marcus Wu",
      "url": "https://github.com/marcuswu/Curta-Type-I-3x",
      "revision": "7023381a…",
      "license": "CC-BY-NC-SA-4.0",
      "changes": "Motion, controls, springs and operation added; the CAD is imported unchanged."
    }
  ],
  "notices": ["CREDITS", "LICENSE", "THIRD-PARTY-NOTICES"],
  "contents": {
    "document": { "path": "document.json", "format": "machinome-export", "version": 8 },
    "app":      { "client": 1 },
    "source":   { "path": "source/" }
  },
  "requires": []
}
```

The Curta's published file would carry neither `repository` nor
`contents.source`, its source being private.

| Field | Required | What it holds |
|---|---|---|
| `format`, `version` | Yes | `"mach"` and the envelope's version, which is machinome's release version until 1.0. The same pair of names the document uses, whose own version stays apart |
| `title` | Yes | The machine's name |
| `license` | Yes | One SPDX expression for everything in the file. `LicenseRef-…` for a licence SPDX has no name for, its text among the notices |
| `copyright` | No | The copyright notices, each as its holder wrote it |
| `homepage` | No | Where the machine is published |
| `repository` | No | Where the source lives: `url`, `revision`, `dirty` |
| `derived_from` | No | Each work this one adapts: `title`, and where known `author`, `url`, `revision`, `license`, `changes` |
| `notices` | No | Text files in the file that a reader shows as they are: the project's `CREDITS` and `NOTICE`, the licence texts, third parties' notices |
| `contents` | Yes | What the file holds. `document` always; `app` and `source` when present |
| `requires` | Yes | What a reader must understand; may be empty |

What the assessment compared the first sample against: what CC BY 4.0 asks
of an attribution (the creator, the copyright notice, the licence, a link to
the material, what was changed); the policy's rule for a project's
`CREDITS` (the original's title, URL, author, licence and version, and the
simulation's author); the Curta's and SO-ARM100's `CREDITS`; the site's
`project.yaml`; and the names used by SPDX, npm's `package.json`, Python's
package metadata, glTF, EPUB and 3MF. What changed from the first sample:

- **`source` became `repository`,** with `url` inside. The first sample had
  `source` for the pointer, `sources` for the files and `source` again as an
  address inside `derived_from`.
- **`derived_from` gained `revision` and `changes`.** The policy asks for the
  original's version, and CC asks that changes be indicated.
- **`notices` is new.** Every licence in the catalogue asks that its text or
  a notice travel with the work, and the app carries React under MIT. The
  project's own `CREDITS` travels the same way and says what the fields do
  not reach: for the Curta, Curt Herzstark, Contina and the mods' author.
- **`homepage` is new.** CC asks for a link to the material, and the Curta's
  repository is private.
- **`license` covers the whole file,** third parties included, as an SPDX
  expression does for a package: `CC-BY-NC-SA-4.0 AND MIT` for the Curta,
  `CERN-OHL-S-2.0+ AND Apache-2.0` for SO-ARM100.
- **`app` lost its path.** The document already names the app's files; the
  record keeps only the client interface the app was compiled for.

Spelled `license`, as SPDX and every packaging format spell it; the site's
records write `licence`. Names are in snake case, as the document's are.

Considered and left out, each addable later because a reader ignores what it
does not know: a preview picture (the site and the studio's hub both show
one, so it is the likeliest next field), the tool that wrote the file, a
date, a description, the kind of model.

The proposal assumes **one file holds one model**. The Curta declares four.

**The notice files.** The agent's account of 15 December, for the Curta's
published file. Its rule, that a notice is copied from where its author
wrote it and never composed by the export, was replaced on 16 December for
`CREDITS`, which the export now writes from the `Copyright` instances, and
the project's `NOTICE` no longer travels: see "The `Copyright` declaration".
The table's `CREDITS` row and the two last notes below are as they stood on
15 December.

| File | Comes from | Holds |
|---|---|---|
| `CREDITS` | The project's root `CREDITS`, copied whole | The original's title, address, author, licence and revision; who else is credited (Curt Herzstark, Contina, the mods' author); the simulation's author, copyright line and what it added or changed; which licence covers what |
| `LICENSE` | The project's root `LICENSE`, copied whole | The legal text of CC BY-NC-SA 4.0, 437 lines, as upstream carries it. CC's disclaimer of warranties, which a sharer must keep a notice of, is in it |
| `THIRD-PARTY-NOTICES` | Written by the app's build, from the packages the bundler put into the app | For each package its name, version, licence and its own licence file whole. For the Curta's app: react 19.3.0, react-dom 19.3.0 and scheduler 0.28.0, all MIT, "Copyright (c) Meta Platforms, Inc. and affiliates." |

- **The first sample's `LICENSES/MIT.txt` was wrong.** MIT asks that the
  copyright line travel with the permission text, and the line is each
  author's own, so one generic text per licence does not serve.
- **The licence's text is copied whenever the project has one,** on the
  pilot's decision. By the agent's reading of the texts, CC BY-NC-SA 4.0
  would accept a link ("include the text of, or the URI or hyperlink to,
  this Public License") while MIT and Apache-2.0 ask for the text itself.
  The Curta's is 20.8 kB, 6.4 kB compressed. Copying always spares judging
  it licence by licence.
- **A project's `NOTICE` travels the same way** when it has one, as
  SO-ARM100 does for its Apache-2.0 material.
- **Not in the file:** the viewer's and the client's licence texts. Neither
  program is in the bundle; each carries its licence beside itself.
- **The Curta's records are not ready for it.** On its main branch `CREDITS`
  is untracked and the `NOTICE` it refers to does not exist. Its text
  describes the repository (which files are under which licence, software
  under AGPL), predates the policy of 13 December, and would reach a
  recipient who has none of those files. Bringing the records to the policy
  is already a step of the Curta's own work below.

**How it grows.**

- **A reader ignores fields it does not know.** A new optional field never
  breaks an older viewer.
- **`requires` names what a reader must understand.** A viewer that finds a
  name it does not know there refuses the file and says which. It is empty
  for the Curta and no project fills it today; it is in the first version
  because a viewer written before the field existed would not check it.
  glTF (`extensionsRequired`) and PNG (critical chunks) grow this way. An
  example of an entry: `meshes.draco`, were compressed meshes allowed.
- **A new major version** is the one thing that makes every older reader
  refuse.

**The container.** The pilot's first words were "a gzipped bundle". The
agent proposed a zip whose first entry is the record, stored uncompressed,
and packed the Curta both ways; the pilot accepted the zip:

| | Gzipped tar | Zip, record stored first |
|---|---|---|
| Size | 13,266,247 bytes | 13,262,501 bytes |
| Reading the record | Decompress from the start | Plain text at byte 42 of the file |
| Reading the licences of many files | Fetch and decompress each | Fetch the first kilobyte of each |
| Reading one mesh | Decompress everything before it | Jump to it |
| Tools | `tar` | Any zip tool |
| In the browser | Native | Native inflate, and about a hundred lines to read the index (the agent's estimate, unbuilt) |

EPUB, 3MF, OpenDocument, USDZ and Python wheels are zips.

**The source inside.** Measured on the Curta at `f2f429e`:

| | Size |
|---|---|
| The lean bundle: document, meshes, app | 13.3 MB |
| The source, 1,157 tracked files, zipped | 38.9 MB |
| A `.git` without history | 37.7 MB |

Most of the source's weight is the original design's CAD and STL files; the
Python is 3.9 MB. A `.git` without history is the same files a second time,
so the file would grow from 52 MB to 90 MB. The agent tested the pointer in
its place: the source files alone unpacked, `git init`, that one revision
fetched from the Curta's repository, a reset to it. `git status` was clean
and the folder was a normal clone from there. The fetch brought the same
37.7 MB, only for whoever wants to sync. Against the `.git` itself:

- **Safety.** A `.git` folder is not inert: its configuration and hooks can
  run commands when git is used in it.
- **Weight.** Everyone downloads it, those who only view included.
- **Neutrality.** It ties the format to git; a pointer serves any
  repository.

The pointer cannot sync when the repository is gone or out of reach. The
source is still in the file then, without the link to its history. The
export already writes the revision and whether the tree was dirty; the
repository's address is the new part.

**Left out,** with nothing needing them: signatures and a checksum per
file. `requires` leaves room for them.

## The `Copyright` declaration

Decided on 16 December 2026: a project declares the record's facts in the
model. The agent had proposed `pyproject.toml` (the standard `[project]`
table and a machinome table beside it); the pilot refused it because one
project file may hold several machines. Checked the same day: one file of
the catalogue declares thirteen models of seven machines, each with its own
origin.

What the pilot said: a `Copyright` class, an instance of which is assigned
to the root node; another instance may be assigned to parts, most likely on
one base class the parts inherit; one instance handles copyright, licence
and credits; the name stays `Copyright`.

What the agent found, 16 December:

- **It reserves no name.** A `Copyright` is recognised by its type under
  whatever attribute name the project gives it, as `App` and `Layer` are.
- **The Curta has the base class.** `SourcePart(StepNode)` in
  `simulation/standard/parts.py` is inherited by 131 part classes of the
  upstream CAD. Seven `StlNode` classes that load the upstream print files
  share no base.
- **The precedent for the name.** Debian's machine-readable `copyright`
  file holds holders, licence, upstream name and source address together.
  From memory, not checked.

The agent's account of how the record is filled, not approved:

| Record field | Comes from |
| --- | --- |
| `title`, `license`, `copyright`, `homepage` | The `Copyright` on the published root |
| `derived_from` | Every other distinct `Copyright` found on a node of the tree |
| `version`, the revision, `contents`, `requires`, the third parties' notices | The export itself |

Accepted on 16 December: nothing is written per part. The declaration is
per part and only the record's list is written. What is lost: a reader of
the binary alone cannot tell whose a mesh is. A later release can add it
without breaking older viewers, which ignore fields they do not know.

Accepted on 16 December: how the credits and the notices are built.

| File in the `.mach` | Built from |
| --- | --- |
| `CREDITS` | Written by the export, one block for each `Copyright` instance |
| `LICENSE` | Copied from the file the root's instance names |
| Another licence's text | Copied from the file an origin's instance names, when it differs from the root's |
| `THIRD-PARTY-NOTICES` | Written by the export from the app's bundled packages |

The Curta's `CREDITS` as accepted:

```
Curta Type I 3x
License: CC-BY-NC-SA-4.0, text in LICENSE

CAD, print files, drawings and manual
Curta Type I 3x, by Marcus Wu
https://github.com/marcuswu/Curta-Type-I-3x
Revision 7023381a6d1c8797d84ae146abf47f4403b7f780
License: CC-BY-NC-SA-4.0
Original calculator design: Curt Herzstark; the Curta was produced by
Contina AG Mauren.

Motion, controls, springs and operation
Copyright (C) 2026 Luis Henrique Cassis Fagundes
Credit: Luis Fagundes
License: CC-BY-NC-SA-4.0
The CAD is imported unchanged.
```

- **Each instance says what it covers,** and may carry a free text, as the
  Curta's credit to Herzstark and Contina needs.
- **No line is invented for an origin.** The upstream Curta declares its
  licence and supplies no copyright notice (its `README` and `LICENSE`,
  read on 16 December); its author is named as author.
- **The root's instance means two things:** the published machine (title,
  licence of the whole) and its adapter's contribution. Where the two
  licences differ, as in SO-ARM100, one instance cannot say both; no
  project published this way needs it.
- **The licence text stays a file.** An MIT or BSD text carries its
  author's own copyright line, so it cannot be built from an identifier.
- **No `NOTICE` is built.** The projects' `NOTICE` files list repository
  paths and licence history. An upstream `NOTICE` that Apache-2.0 requires
  carrying would be a file named on that origin's instance; the Curta has
  none.
- **Not part of this:** the `CREDITS` the policy requires at the root of
  each repository. Whether it is written from the instances is not said.

Accepted on 16 December: the interface. Every argument is given by name;
only `license` is required on every instance.

| Argument | Holds |
| --- | --- |
| `license` | The licence, as an SPDX expression |
| `title` | The work's title |
| `covers` | What its holder made |
| `author` | The name to credit |
| `notice` | The copyright line or lines, exactly as the holder wrote them |
| `url` | Where the work is published |
| `revision` | The revision the project started from |
| `changes` | What was done to this work's material |
| `license_file` | The file holding the licence's text, relative to the project's root, the folder of `pyproject.toml` |
| `note` | Free text, written last in the block |

```python
# simulation/copyright.py
from machinome.copyright import Copyright

curta = Copyright(
    title='Curta Type I 3x',
    license='CC-BY-NC-SA-4.0',
    license_file='LICENSE',
    covers='Motion, controls, springs and operation',
    author='Luis Fagundes',
    notice='Copyright (C) 2026 Luis Henrique Cassis Fagundes',
    url='https://…',
)

wu = Copyright(
    title='Curta Type I 3x',
    license='CC-BY-NC-SA-4.0',
    covers='CAD, print files, drawings and manual',
    author='Marcus Wu',
    url='https://github.com/marcuswu/Curta-Type-I-3x',
    revision='7023381a6d1c8797d84ae146abf47f4403b7f780',
    changes='Imported unchanged.',
    note='Original calculator design: Curt Herzstark; the Curta was '
         'produced by Contina AG Mauren.',
)
```

- **Recognised by type,** assigned in a class body under any name and
  inherited by subclasses. It never changes once made and imports nothing
  of machinome.
- **Required only where a `.mach` is written.** The export refuses a root
  without exactly one instance, or with one lacking a `title`. Every other
  command ignores it.
- **Each instance is listed once.** The root's is the machine's own; every
  other instance found on a node of the tree is an origin.
- **`license_file` is not relative to the declaring class,** as an `App`'s
  path is: one instance is assigned to classes in several folders.
- **The record gains `covers`, `note` and the root's `author`,** optional,
  so that the record holds everything `CREDITS` says.

Accepted on 16 December: what it means on a node. The pilot's question: on
the root it means the model's code, on an `StlNode` it means the STL and not
the leaf's source, so what does it mean on an internal node or on a leaf
that designs in code? One meaning serves all: whose work the node puts into
the published machine. A `.mach` holds no Python and no STL, only meshes and
a document.

| Node | What it puts into the machine | Its `Copyright` names |
| --- | --- | --- |
| The root | The machine: arrangement, motion, controls, and every part that says nothing else | Whoever built the machine |
| A leaf that loads a file | The file's shape, re-encoded as a mesh | The file's author |
| A leaf that designs in code | The solid its code draws | Whoever designed that solid |
| An internal node | A sub-machine: its arrangement and the parts under it that say nothing else | Whoever built that sub-machine |

- **No kind of node is forbidden one.** The root is a role and not a class:
  the Curta declares four roots and any node can be exported alone, so the
  same instance is the machine's own in one file and an origin in another.
  A leaf in code may draw another's design: in the clocks project 82 files
  import the upstream library (a text search, 16 December).
- **Refused:** two instances on one class under two names, when the class
  is made; a root without an instance or without a `title`, when a `.mach`
  is written. A subclass assigning another instance replaces its base's.
- **Not checked:** whether a declaration is true.

Noted, not a decision:


- **`pyproject.toml` is not read.** 22 of the catalogue's 77 project files
  declare `license` in the standard `[project]` table; the two can drift.

## The client's interface

As the pilot locked it on 15 December 2026. Nothing of it is built. Reading
is immediate, from a copy the client keeps; everything that asks answers a
promise.

```ts
import { Viewport, model, useValues, useLayers, view, highlight } from '@machinome/client';

// What the bundle declares: plain data
model.kind                  // 'posed' | 'mechanistic' | 'event-driven'
model.inputs                // { crank_rotation: { default, range, unit }, ... }
model.instructions          // { 'Turn crank': { by, duration } }

// Reading: the component re-renders on every change, whoever made it
useValues()                 // { crank_rotation: 720, digit_1: 3, ... }
useLayers()                 // { layers, shown, show }

// Asking
model.move(input, { to })              // one pose            -> { end, stop }
model.glide(input, { to, seconds })    // one pose a frame    -> { status, end, stop }
model.play('Turn crank')               // a declared instruction, glided
model.stop()                           // stops the glide or play in course
model.reset()

// The picture
<Viewport />                           // where the picture goes
view.set(v)   view.get()
highlight(parts, { color })            // -> a function that removes it
```

- **One set for all three kinds of model.** Today's in-page helper has a
  set per kind: `useMachine` and `usePlay` for event-driven, `usePose` and
  `usePlayer` for posed, and the run handle for mechanistic. The Curta's one
  panel serves two kinds and carries its own adapter to do so; that is the
  evidence for one set.
- **A mechanistic model adds its clock:** `model.start()`, `model.pause()`
  and `model.rate(input, rate)`, shaped as its run is today.
- **`glide` and `play` run in the client,** asking one pose a frame with
  `move`. An app with an unusual motion writes its own loop on `move`.
- **The import is left open when the app is compiled.** The viewer supplies
  the client in the app's frame.
- **Not in it:** the viewer's live handle (`useViewer()` cannot cross to the
  frame), and where a part is on the screen or drawing over the picture,
  which is Faze4's case and still open.

## What the spike measured

A spike on the event-driven Curta, 14 December 2026, viewer 0.9.0 with
viewer API 32, nothing changed in the viewer or in the Curta's repository.
The viewer stood in a frame behind a bridge of about 130 lines written on
its public handle; the Curta's app was built against a client of about 230
lines in place of the helper. The bundler's input list for that app held 32
files and none from the viewer's sources. The spike's files were in a
scratch folder that has since been cleared; these numbers are what remains.

One crank turn of 6 s, medians of three runs, on the Curta's "Skeleton"
layer at about 41 frames a second:

| | App in the viewer's page | Messages, app asks each pose | Messages, viewer draws |
|---|---|---|---|
| Poses drawn | 242 | 243 | 244 |
| Time between drawn poses, median / 95th percentile | 24.7 / 32.8 ms | 24.6 / 31.3 ms | 24.4 / 31.8 ms |
| Whole turn | 6,035 ms | 6,038 ms | 6,036 ms |
| Press to first motion drawn | 35 ms | 42 ms | 52 ms |
| Readings change after the picture | 1.6 ms | 1.9 ms | 3.1 ms |
| Poses applied after Stop | 0 | 0 | 1 |

- A message cost 1.2 ms (worst seen 3.0 ms) on a request the machine takes
  about 10 ms to answer. With the frame forced into another browser process
  it was 1.6 ms (worst 6.8 ms) and the other figures did not change.
- Stepping the carriage and moving a slider gave the same picture.
- Porting the Curta's app to ask each pose changed one file by one `await`.

What it does not show:

- **A real graphics card.** It was headless Chromium on a software
  renderer. The full machine drew under 4 frames a second in every version,
  with identical pose counts over one run each.
- **Other browsers.** Only Chromium.
- **The mechanistic model.** Only the event-driven Curta was ported.
- **Anything pinned to the moving picture.** The Curta has none. Faze4's
  labels are the one case in the catalogue.
- **Drags.** Not run.

The pilot tried the three versions by hand on 14 December and saw no
difference between the two message versions.

## The shape of the binary today

A fresh export of the event-driven Curta, 15 December 2026, at the Curta's
`f2f429e` with a dirty tree:

```
manifest.json            the document                 2.07 MB on disk
models/                  158 STL files, binary        36 MB
app-<hash>.js, .css      the app, compiled            257 kB, 86% of it React
index.html               the viewer's page
machinome-viewer.js      the viewer
```

No STEP file is shipped. The 39 flexible parts have no mesh: their shape is
in the tree as formulas.

The document without its indentation is 1.05 MB: `bindings` 683 kB (12,060
named formulas), the tree 266 kB (628 nodes), the event-driven machine's
rules 113 kB (160 commits, 39 bounds, 2 limits), `pieces` 51 kB (150 parts).
Compressed for serving, the indented file is 152 kB and the plain one
135 kB.

What the viewer does not need to show and operate the machine:

| Content | Size | Read by |
|---|---|---|
| `pieces`: names of the Python classes, the STEP path, count, size, volume, watertight | 48 kB | The studio's package of parts; never the viewer |
| Mesh file names carrying the class and the Python file name | 43 kB | Nobody; the name is an address |
| `mtime` on every node | 17 kB | The viewer in live development only |
| `description` and `stated_by` on the machine's rules | 21 kB | The viewer, to word a refusal; **it refuses a document without them today** |
| `source`: the Git revision | under 1 kB | Nothing in the viewer |

Together about 129 kB, 12% of the document. Node names in the tree are
needed: layers, highlights and apps address parts by them. The point of a
lean binary is therefore what it says about the private source, more than
its size.

## The changes, in the order the Curta needs them

**Accepted on 16 December**, replacing the list of 15 December kept below
for its notes:

| # | Change | Where |
| --- | --- | --- |
| 1 | The lean export | Framework |
| 2 | The `Copyright` declaration | Framework |
| 3 | The export writes a `.mach` and the viewer loads it | Framework and viewer |
| 4 | The viewer answers an app by messages | Viewer |
| 5 | The message client | New LGPL package |
| 6 | The viewer starts a bundle's app in a frame and places the picture | Viewer |

Then, in the Curta's repository: its app ported, its `Copyright` declared,
its file published. Deferred, out of this campaign: the source inside the
file and the studio opening a `.mach`. The mechanistic run by messages is
in this campaign, on the pilot's word of 16 December: see "Two modes of one
machine". Not settled: whether the two modes are made one machine in the
framework before or after, labels over the picture, and the second spike.

The list of 15 December:

A list the pilot asked for on 15 December, to be cut into OpenSpec changes.
The names are the agent's suggestions. Each is proposed and ratified on its
own; this list ratifies none.

1. **`export-a-lean-binary`** (framework, and the viewer for one field).
   An option of `machinome export` that writes only what the viewer needs:
   no `pieces`, no `source`, no `mtime`, mesh files named by their hash
   alone, the document without indentation. The default export is
   unchanged, and the studio keeps reading the full document. Open in the
   proposal: the option's name, the exact list, and what becomes of
   `description` and `stated_by`, which the viewer requires today. It
   depends on nothing else here.
2. **`answer-a-page-by-messages`** (viewer). As approved it read "the
   viewer, standing in a frame, answers the page that embeds it"; with the
   bundle as one file it is the app's frame that the viewer answers, and the
   name wants revising. It answers: what the document declares, one
   pose of an event-driven machine, one pose of a posed model, reset, the
   shown layer, a highlight, the view; and it says when the bank, the pose
   or the layers change, whoever changed them. The messages carry a version.
   Only GPL files are touched.
3. **`give-an-app-a-message-client`** (a new package, LGPL). The client an
   app imports: the picture's place, the readings as hooks, the requests as
   promises, and a one-line glide that runs the frame loop on top of single
   poses. Built to its own file with its source beside it. Its tests hold
   the wall: every file carries the LGPL line, and its build takes no input
   from outside its own folder. Open in the proposal: which LGPL version,
   and the package's name. Only LGPL files are touched.
4. **`build-an-app-as-the-page`** is withdrawn with the drawing it came
   from. What replaces it has not been listed with the pilot. The agent's
   suggestion is two changes: one in which the export writes the bundle as
   one file and the viewer loads it, with the attribute renamed
   `data-machinome-bundle`; and one in which the viewer starts a bundle's
   app in a frame with the client and places the picture where the app says.
   Open there: whether every export writes a bundle or a loose document
   remains, and what becomes of pages that carry the released attribute
   `data-machinome-widget`.
5. **`run-a-mechanistic-model-by-messages`** (viewer and client). The
   Curta's one app is declared on both its models, so its mechanistic model
   needs its run reached by messages before that model is published.

Then, in the Curta's own repository and under its own records, not as a
framework change: the app ported to the client, the licence records brought
to the policy, and the binary published with the lean option. This is the
validation of the changes above.

The mechanistic run is already asked by promises today (`move`, `rate`,
`trigger`, `reset`, `step` all answer one), so item 5 changes its shape
little.

For the projects that publish their source, and only if messages become the
one way:

6. **`tell-an-app-where-a-part-is-on-screen`** (viewer and client). Faze4's
   labels follow parts of the moving picture. Over messages a label could
   trail the picture by a frame while the camera moves. This is the untested
   case, and it is measured before the next item is proposed.
7. **`retire-the-in-page-app`** (viewer), after the catalogue's apps are
   ported in their own repositories. The helper `@machinome/viewer/app` and
   the loading of an app into the viewer's page are removed.

## Two modes of one machine

Raised by the pilot on 16 December 2026 and not decided: "the way I'm
handling mechanistic is bad... These are not two models, these are two
simulation modes for the same machine", and whether that is fixed before
the `.mach` or after.

**This plan waits on the one simulation model.** The pilot, 17 December
2026, of the plan to make the three kinds one model: "there's the ongoing
binary .mach workflow. That one depends on this." That plan is the
workspace's `workflow/ongoing/unified-simulation-model.md`. Not said:
whether every change listed above waits, or only those that name a kind.

Measured the same day on the Curta's two exports of 15 December:

| | Event-driven | Mechanistic |
| --- | --- | --- |
| Nodes | 628 | 609, every one at the same place in the event-driven tree |
| Nodes only here | 19, its memory (`memory`, `ratchet`, `result_0`…, `turns_0`…), no part | none |
| Meshes, layers, inputs, app | the same | the same |
| Shared nodes that differ | 186 in the expressions that place them, 39 in `flexible`, the root in its name | |
| Own sections | `clocked`, `states` | `program`, `controls` |
| Document version | 8 | 13 |

A shared part is placed by the same operations in both; only the value that
moves it differs, a binding of the event-driven bank in one and a coordinate
of the mechanistic program in the other. In the catalogue six machines are
declared as such pairs of models: the Curta, the Pascaline, Leibniz, Braun,
Sauter and Petersson.

**One app for both, by the same messages.** The pilot's requirement of
16 December. What the Curta's app shows today, read the same day
(`simulation/app/machine.ts`, `clocked.ts`, `running.ts`): its panel
already drives both through one connection of seven requests (`bank`,
`begin`, `duration`, `perform`, `cancel`, `reset`, `refresh`), each mode
implementing it in about 130 lines over the in-page helper. `perform`
answers the same for both: a status (completed, blocked, refused,
cancelled), the travel admitted and the stop met. What the two files do
differently:

| | Event-driven | Mechanistic |
| --- | --- | --- |
| Who times a motion | The app: one `move` a drawn frame, each to the point reached | The run: `move` with a duration in whole ticks, retiring ticks later |
| The answer to a move | At once: where the input ended, the stops | A promise of outcomes; the stops arrive with the committed frame |
| Time | None; the app scales its drawn speed | The run's clock: start, pause, tick |
| The declared instruction | Drawn by the app from its travel and seconds | `trigger(name)` |
| The registers | Digits the bank holds committed | Decoded from the dials' angles in the bank |

The locked client says "one set for all three kinds" and then "a
mechanistic model adds its clock"; it has not been checked against this
connection.

## What is open

As of 15 December 2026, before any change is cut.

Not said by the pilot:

- **A file from a newer release.** With the version following machinome's
  release until 1.0, the rule of a new major version says nothing yet. What
  a viewer does with a file written by a release newer than itself is not
  said.
- **One model or several in a file.** The proposal assumes one, and with
  only the event-driven Curta published no project needs more. Measured on
  15 December: the mechanistic and the event-driven Curta share all 155
  distinct meshes (36.3 MB before compression); their documents are 7.5 MB
  and 2.07 MB on disk. Two files would carry the same meshes twice.
- **Whether the in-page way is retired.** The pilot is not sure. It holds
  back only the seventh change. The messages supporting everything is
  decided, so the fifth and sixth changes are in scope whatever becomes of
  the in-page way. If both stay, the agent's account of how a `.mach` would
  carry either kind of app: the record says which, `"app": { "client": 1 }`
  for an app compiled against the client, which the viewer starts in a
  frame, or the viewer's own API number for an app compiled with the helper
  copied in, which the viewer loads into its page as it does today, from
  the file instead of from an address. The second kind contains the viewer's
  GPL helper, so it is open only to a project that publishes its source
  under a licence the GPL accepts.
- **The fifth change's project is no longer the Curta.** With only the
  event-driven Curta published, the Curta does not need a mechanistic run
  reached by messages. The apps on mechanistic runs are its evidence: a search of the catalogue on 15 December found 22 folders that
  import the in-page helper (the count of 17 above is older and was not
  reconciled), about twelve on posed models, about seven calling a
  mechanistic run (the historical calculators) and three event-driven.

Left to each change's own proposal:

- **The lean export:** the option's name, the exact list, and `description`
  and `stated_by`, which the viewer requires today.
- **The client:** which LGPL version, and the package's name.
- **The bundle:** whether every export writes one, and what becomes of pages
  carrying the released attribute `data-machinome-widget`.

Unmeasured:

- **The arrangement as it now stands.** The spike had the app as the page
  and the viewer in a frame. The viewer as the page, an app started in a
  frame from inside a bundle, and the picture placed where the app says have
  not been tried.
- **What the first spike did not show:** a real graphics card, a browser
  other than Chromium, the mechanistic model, drags.

## The in-page way

Seventeen model apps exist in the catalogue, about 8,300 lines. All reach
the viewer through the in-page helper. Sixteen only set inputs, read values,
highlight and change views; one, Faze4's, also follows parts on the screen.

Two facts bear on whether the in-page way stays:

- **The model-app feature is unreleased.** Replacing the helper costs no
  compatibility now. After a release that carries it, every exported name is
  a promise.
- **Keeping it does not protect the projects that publish their source.**
  Once the viewer answers messages, anyone can write a closed app against
  it, whether or not the in-page way also exists. What is left of keeping
  both is two interfaces to maintain.

The decision is the pilot's and is not made. Items 6 and 7 above wait for
it.

## Beside the framework

- **The records that state the monorepo's one licence** gain their single
  exception when the client package lands: the workspace contract and the
  package READMEs that say it.
- **The site** publishes the binary and records it in its own ledger, under
  its own process.
- **The client is written fresh or relicensed by its author.** It is not
  copied from the GPL helper by anyone else.
