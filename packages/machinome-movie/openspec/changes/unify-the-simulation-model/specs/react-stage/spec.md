## MODIFIED Requirements

### Requirement: A view on a take is posed by restoring its bank

Every view element's frame state carries `bank`. The stage SHALL mount a
view's viewer instance, attach the take transport's machine transport to
it once, with the take's identity, and keep it with the instance; and on
every frame SHALL pose the view through that transport, which restores the
whole bank, its clock `time` included, on the viewer's machine handle,
`machine().restore({identity, bank})`, and then sets the camera: one
restore and one camera call per frame, as before. It MUST NOT advance the
viewer's time: the time the machine shows is the time of the bank the
frame restored, whatever wall time passed between frames. The view's report
SHALL carry the bank the machine holds after the pose.
`window.film.transport(key)` SHALL return the machine transport of the
instance the view element `key` holds. At mount, the stage MUST refuse,
naming the view and the shot: a viewer that gives no machine handle for the
document, and a machine whose identity differs from the take's, naming
both identities and `take.identity`. A movie SHALL need the Viewer API at
which `viewer.machine()` answers `signal`, `run(seconds)` and `stop()` on
every machine, for the reason `take`, and the stage's refusal of an older
viewer SHALL name it.

#### Scenario: A pose by bank
- **WHEN** the stage draws a frame of the counter whose view carries a bank
  with crank 1800, units 5 and `time` 4
- **THEN** the viewer's machine is restored to that bank with the
  counter's identity, the camera is set after it, and the view reports that
  bank.

#### Scenario: The same frame after wall time has passed
- **WHEN** the stage poses a frame of the counter, waits several animation
  frames, and reads the view's report again
- **THEN** the machine still holds the frame's bank, its `time` unchanged.

#### Scenario: The transport reported
- **WHEN** the stage has drawn frames of the counter at the take's start,
  inside a step and at the mark `one`
- **THEN** `window.film.transport` of the view reports, after each, the
  bank the frame carried and the take's identity, at `one` the recorded
  bank; and for a view of the fixture tour, the seesaw's bank and identity.

#### Scenario: A viewer without a machine
- **WHEN** the viewer mounted for a view gives no machine handle
- **THEN** the stage refuses at mount naming the view, the shot and the
  machine it lacks.

#### Scenario: Another machine
- **WHEN** the machine's identity differs from the take's
- **THEN** the stage refuses at mount naming the view, both identities and
  `take.identity`.

#### Scenario: The requirement named
- **WHEN** the movie highlights a part
- **THEN** it needs the Viewer API a film on a take requires, and the
  refusal of a viewer declaring an older one names `take` among its
  reasons.

### Requirement: The tool ships two sets and four elements

The tool SHALL ship the sets `frame` (one slot, `stage`: the whole picture)
and `split` (`left` and `right`: two halves inside the safe inset), which draw
no chrome and which a movie document lists with exactly their shipped slots;
a set a document lists without a module that is neither of them MUST be
refused by name, naming the sets the tool ships, `frame` and `split`. It
SHALL ship the elements `view` (the model through a camera, with its
highlight and marks), `source` (a pinned excerpt, typed and lit), `title`
(words shown on cue) and `picture` (a still or clip shown on cue); a project
MUST NOT register a set or element under a shipped kind.

#### Scenario: A document asks for the paper page
- **WHEN** a movie document's stage block lists `paper` without a module
- **THEN** `check` refuses it, naming `stage.sets.paper` and the sets the tool
  ships, `frame` and `split`.

#### Scenario: A project set of the kind `paper`
- **WHEN** a project declares a set whose kind is `paper`, with the stage
  module that draws it
- **THEN** it is accepted as any project set, since the tool ships no set of
  that kind.

#### Scenario: The shipped split with a wrong slot
- **WHEN** a document lists `split` with the slots `left` and `middle`
- **THEN** it is refused naming `stage.sets.split` and its shipped slots.

### Requirement: One stage bundle per movie, typed from the document and rebuilt by content

The tool SHALL bundle, for each movie, its own stage runtime with the stage
modules the document names into one script and one stylesheet under
`<root>/_build/stage/`, and SHALL generate from the document's stage block
the types of each project set's props and slots and each project element's
props and actions' parameters. When a module is TypeScript, the modules
SHALL be checked against those types, and a mismatch MUST be refused by
`check`, naming the module and what the check found, whether or not the
chapters' takes are cached, so it is found before `speech` is run. The
bundle SHALL be rebuilt only when the content of one of its inputs changes
(the runtime and the take transport, a module or a file it reads, the
stage block, the versions of the bundler, the type checker and React),
never because of a modification time. The bundle SHALL NOT depend on where
the tool's checkout or the project lies: every file it embeds a name of
SHALL be named relative to the tool (its runtime, the take transport and
the pose rule it imports, and its packages) or to the project
repository, so the same tool content and the same project content bundle
to the same bytes, and the bundle's key SHALL be computed over those names
and the files' content, so a checkout reuses a bundle another checkout of
the same content built. `check` SHALL report the bundle it built or reused,
with the SHA-256 of its script and the SHA-256 of its stylesheet, so a
change to either shows in the line.

#### Scenario: A prop of the wrong type
- **WHEN** `stage.tsx` reads the `Jobs` prop `jobs` as a string while the
  document declares it a `list`
- **THEN** `check` refuses, naming `stage.tsx` and the prop, and nothing is
  requested from the speech provider.

#### Scenario: A touched module
- **WHEN** only the modification time of `stage.tsx` changes between two runs
  of `check`
- **THEN** the second run reuses the bundle and reports it as reused.

#### Scenario: A changed stylesheet
- **WHEN** a stylesheet `stage.tsx` imports changes, and nothing else
- **THEN** the next `check` rebuilds the bundle and its `Stage:` line
  reports the stylesheet's new hash beside the script's unchanged one.

#### Scenario: Two checkouts, two copies of the project
- **WHEN** a movie's stage is bundled by one checkout of the tool from one
  copy of the project, and by another checkout of the same tool content,
  elsewhere, from another copy of the same project content, elsewhere
- **THEN** the two scripts are the same bytes, the two stylesheets are the
  same bytes, no name in either is a path of the machine, the script names
  the take transport `videomaker/transport/take.ts`, and the record the
  bundle's key is computed over names it and the pose rule it imports
  `videomaker/transport/take.ts` and `videomaker/src/take.mjs`.

#### Scenario: A second checkout reuses the bundle
- **WHEN** a second checkout of the same tool content bundles the stage of a
  movie whose bundle the first checkout built, unchanged since
- **THEN** it reuses that bundle and reports it as reused, with the same
  hashes.

## RENAMED Requirements

- FROM: `### Requirement: The tool ships two sets for movies, three for episodes, and four elements`
- TO: `### Requirement: The tool ships two sets and four elements`
