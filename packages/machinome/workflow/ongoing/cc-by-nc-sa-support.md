# CC BY-NC-SA support: a binary the viewer runs

Plan, provisional. Written 15 December 2026 from the workspace conversation
of 14 and 15 December, in which the pilot assessed how a project whose design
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
| 15 Dec | The client ships as its own file beside the app, with its source, and the app loads it when the page runs. |
| 15 Dec | The document keeps its informative content by default ("it's a good thing that this information is all there"). The builder gets an option that makes a binary lean for the viewer, used when publishing a model, outside the studio. |

Not settled, and not to be read as settled: whether messages become the only
way an app reaches the viewer, or stand beside today's in-page way. The
pilot liked the messages and was unsure about keeping two ways. The agent's
take was one way. See "The in-page way" below.

## The boundary

Three programs and one body of data, each under its own licence.

```
 the page: the binary                          the frame: the viewer
┌───────────────────────────────┐            ┌───────────────────────────┐
│ the app, compiled             │            │ the viewer                │
│ React (MIT), copied in        │  messages  │ reading the document      │
│ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ │ ◄────────► │ and the meshes            │
│ the client (LGPL), own file   │            │                           │
└───────────────────────────────┘            └───────────────────────────┘
```

| Piece | What it is | Licence | Source published |
|---|---|---|---|
| The document and the meshes | Data the viewer interprets; object code of the model's Python and a rendering of the design | The project's (CC BY-NC-SA for the Curta) | No |
| The app | A program of its own, compiled from TSX, with React copied in | The project's | No |
| The client | A library the app loads at run time; it posts messages and keeps a copy of the answers | LGPL | Yes, beside it |
| The viewer | A separate program in a frame | `GPL-2.0-or-later OR CERN-OHL-S-2.0+`, unchanged, no exception | Yes |

The agent's reading of why this holds:

- **The document and meshes are data.** A program that interprets data does
  not put its licence on the data (the FSF's interpreter position).
- **An app in the viewer's own page is not separate.** Today the viewer's
  bundler copies the viewer's helper into each app, and the viewer runs the
  app inside its page and hands it its live handle. That is a plug-in
  combined with the viewer. The pilot is never in breach of their own
  licence, but a recipient who passes both on is bound by the viewer's GPL
  for the combination and cannot meet it without the app's source.
- **Across messages the app is a separate program.** Nothing of the viewer
  is in the app's page, and what crosses is in the document's own terms: an
  input's name, a value, a layer's key, the bank.
- **The client is the one piece linked into the binary's page,** so its
  licence decides. The LGPL allows a closed program to use it provided the
  recipient can replace the library with a modified copy (LGPL 2.1
  section 6, LGPL 3 section 4). A client minified into the app's file would
  not allow that; a client in its own file does.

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
2. **`answer-a-page-by-messages`** (viewer). The viewer, standing in a
   frame, answers the page that embeds it: what the document declares, one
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
4. **`build-an-app-as-the-page`** (framework and the viewer's bundler). A
   declared app is compiled with React and without any viewer code, loads
   the client's file at run time, and is the page; the viewer is a frame in
   it. The export writes the app's page, the app, the client and its source,
   the viewer's page and the viewer, the document and the meshes.
   `machinome develop` and the studio's floor show an app the same way.
5. **`run-a-mechanistic-model-by-messages`** (viewer and client). The
   Curta's one app is declared on both its models, so its mechanistic model
   needs its run reached by messages before that model is published.

Then, in the Curta's own repository and under its own records, not as a
framework change: the app ported to the client, the licence records brought
to the policy, and the binary published with the lean option. This is the
validation of the five changes above.

For the projects that publish their source, and only if messages become the
one way:

6. **`tell-an-app-where-a-part-is-on-screen`** (viewer and client). Faze4's
   labels follow parts of the moving picture. Over messages a label could
   trail the picture by a frame while the camera moves. This is the untested
   case, and it is measured before the next item is proposed.
7. **`retire-the-in-page-app`** (viewer), after the catalogue's apps are
   ported in their own repositories. The helper `@machinome/viewer/app` and
   the loading of an app into the viewer's page are removed.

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
