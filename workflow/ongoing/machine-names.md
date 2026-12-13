# Posed, mechanistic, event-driven: one name for each kind of machine

Plan, provisional. Written 13 December 2026 from the workspace conversation
of that day, in which the pilot ruled that the three kinds of machine are
named **posed**, **mechanistic** and **event-driven**, that these names are
used across the framework, and that the user manual defines them. Working
record, not a promise: nothing here is ratified, no ADR is accepted by it,
and a baseline spec or an accepted ADR outranks every sentence. The ruling
and the definitions are the pilot's; the order of the work, the counts and
the recommendations are this note's, and each decision listed under "Open
decisions" is still the pilot's to make. Counted on `main` at `11aaaaf5`.
It is recorded at the repository's root because the names cross the
framework, the viewer, the studio and the movie packages.

## The ruling

| Name | The word it replaces | What selects it |
|---|---|---|
| **posed** | untimed | no `State` and no `Time.running()` |
| **mechanistic** | running | `time = Time.running()` on the root |
| **event-driven** | clocked | a `State` anywhere in the tree |

"Untimed", "running" and "clocked" stop being names for a kind of machine.

## Where the names come from

The projects named them first. The Pascaline names its three roots posed,
mechanistic and event-driven, and the Curta was renamed to match on
1 October 2026 (`Calculators/Curta-Type-I-3x`, `f2ad951`, "Rename Curta
models to posed, mechanistic and event-driven"): `PosedCurta`,
`MechanisticCurta` in `simulation/mechanistic.py`, which declares
`Time.running()`, and `EventDrivenCurta` in `simulation/event_driven.py`,
which declares its `State`s and no `time`.

The framework's own words have cost something each time they met a reader:

- **"Clocked" names a clock the machine need not have.** The manual has to
  say so: its table has a row "clocked, no clock", and the agents' contract
  states in bold that "it is the `State` that makes a model clocked, not the
  clock". Neither the Curta's nor the Pascaline's event-driven root declares
  a `time`.
- **"Running" is what every simulation does.** The manual's page is titled
  "Three ways a machine runs" and one of the three is "Running";
  `sim.run(duration)` steps a posed machine.
- **Two vocabularies already disagree in one deliverable.** The movie
  package's finding 38 (`packages/machinome-movie/workflow/warts.md`): the
  Curta film's README names `export/event_driven_curta` while its document
  reads `export/clocked_curta`.
- **The catalogue is split.** Among project Python files named for a kind,
  98 say `running` and 25 say `clocked`; 12 say `mechanistic`, 9
  `event_driven` and 8 `posed`.

## Definitions

Draft wording for the manual, to be settled with the pilot before any page
is written from it. Each definition says what the machine keeps between two
instants, because that is what differs; what a machine does at one instant
is a pose in all three.

**Posed.** A posed machine keeps nothing. Every position is a formula of
the current inputs: ask for a crank of 720 and the drums stand where two
turns put them, whatever happened before. A root that declares no `State`
and no `Time.running()` is posed, whether it declares no `time`,
`Time(loop=seconds)` or `Time.elapsed()`.

**Mechanistic.** A mechanistic machine moves as the mechanism does: each
part is carried by the parts that drive it, by increments, from where it
stood. The simulation owns every driver and every joint coordinate and
keeps their history; a law is integrated, a joint's range is a stop that
blocks the input pushing against it, and the pose depends on the path taken
to reach it. `time = Time.running()` on the root selects it.

**Event-driven.** An event-driven machine remembers a few declared values
and changes them only at events: a register that advances when a stroke
ends. Between two events every position is a formula of the inputs and the
remembered values. A `State` anywhere in the tree selects it. It has a clock
only if the root also declares `time = Time.elapsed()`.

The two axes stay independent, as `concepts/execution-models.rst` already
states them, with the kinds renamed:

| time base | no `State` | a `State` |
|---|---|---|
| undeclared | posed | event-driven, no clock |
| `Time(loop=seconds)` | posed, looping | refused |
| `Time.elapsed()` | posed | event-driven, with a clock |
| `Time.running()` | mechanistic | refused |

## Words that stay

- **A pose, to pose.** The state of any machine at an instant, and the act
  of computing it. "Posed" as a kind is always "a posed machine", "a posed
  model", "a posed root"; the manual already writes it so (286 lines in 140
  files of the repository).
- **A clock, `Time`, elapsed time.** The time base, and the banked clock of
  an event-driven machine that declares `Time.elapsed()`.
- **An event.** Already the framework's word for what an event-driven
  request locates on its path.
- **Running, in its ordinary sense.** A running server, a running build, a
  test that is running. Only "running machine", "running root", "running
  model", "running document", "running simulation" and their like are the
  retired name.
- **A run, `sim.run()`.** Stepping a simulation of any kind.

## Where the retired words are

Lines and files matching each word, case ignored. "Running" is counted by
a pattern for its machine sense (`running machine|model|export|document|
root|simulation|law|bound`, `Running` before a capital, `'running'`), so
its figures are approximate; the others are exact.

| Where | clocked | untimed | running |
|---|---|---|---|
| Framework source, `packages/machinome/machinome` | 261 / 14 | 18 / 7 | 120 / 18 |
| Framework tests | 561 / 56 | 82 / 21 | 420 / 55 |
| Manual: `concepts`, `tutorial`, `howto`, `reference` | 159 / 34 | 3 / 3 | 81 / 31 |
| Manual: `project` (changelog, release pages) | 21 / 3 | 0 | 15 / 3 |
| Framework ADRs, `docs/adrs` | 202 / 20 | 43 / 14 | 101 / 27 |
| Framework baseline specs | 226 / 6 | 33 / 9 | 291 / 15 |
| Framework OpenSpec changes, archived and open | 1976 / 192 | 421 / 140 | 1298 / 256 |
| Framework `workflow/` | 207 / 19 | 56 / 13 | 155 / 27 |
| Viewer source | 871 / 50 | 0 | 60 / 20 |
| Viewer tests | 332 / 28 | 0 | 29 / 8 |
| Viewer OpenSpec records | 1730 / 174 | 2 / 2 | 1430 / 99 |
| Viewer `workflow/` | 320 / 28 | 0 | 23 / 15 |
| Viewer `CHANGELOG.md` | 17 | 0 | 7 |
| Studio (the API contract skill, mostly) | 54 / 2 | 2 / 1 | 71 / 16 |
| Movie | 577 / 156 | 0 | 32 / 21 |
| Mechanics | 2 / 2 | 0 | 0 |
| `HISTORY.rst` | 29 | 4 | 17 |

The new names are in the repository 154 times already, 142 of them in the
framework's OpenSpec records, each naming a project's model.

### What a reader of the manual meets

- `concepts/execution-models.rst`, "Three ways a machine runs": the one
  page that defines the three kinds, as Posed, Running and Clocked.
- Pages named for the retired words: `concepts/running.rst`,
  `concepts/clocked.rst`, `tutorial/08-running.rst`,
  `tutorial/09-clocked.rst`, `reference/viewer/running.rst` ("Running
  machines"), `reference/viewer/clocked.rst` ("Clocked machines"), and the
  sections "Running simulation" and "Clocked simulation" of
  `reference/api.rst`.
- The tutorial's sources and their tests: `c08_running.py`,
  `c09_clocked.py`, `test_c08_running.py`, `test_c09_clocked.py`, and the
  exports built from them under `docs/_exports/`.
- The READMEs: the viewer's says "a posed, running or clocked machine".

### What a project author types

Searched over the workspace's project catalogue, Python files outside
virtual environments and build directories:

| Spelling | Files | Projects |
|---|---|---|
| `Time.running()` | 71 | 15 |
| `= State(` | 178 | 8 |
| `Time(loop=` | 20 | 11 |
| `sim.running` | 14 | 3 |
| `machinome.simulation.clocked` | 9 | 1 |
| `Time.elapsed()`, `ClockedError`, `sim.clocked` | 0 | 0 |

No project declares a kind by its name. `State` selects event-driven
without saying so, and nothing selects posed. `Time.running()` is the one
declaration that carries a retired word, and it names a time base, one axis
of the table above, not the kind.

Names that do carry the kind: the module `machinome.simulation.clocked` and
its `Clocked`, `ClockedSnapshot`, `ClockedError`; `sim.clocked` and
`sim.running`; `Root.time.mode`, which answers `'running'`;
`running_root`, `compiled_clocked`, `clocked_block`, `ClockedDocumentError`
in the serializer.

### What a published document and a page carry

- The document's top-level `clocked` block, with `clocked.identity`, and
  its `program` block for a `Time.running()` root
  (`core/serializer.py`, where `body['clocked']` and `body['program']` are
  written). Document versions 1 through 14 are read by the viewer today.
- The viewer's handles: `viewer.run()` returns a `RunHandle` for a
  `Time.running()` document, and `viewer.machine()` a `MachineHandle` for
  one with a `State`. Its widget source exports eighteen `Clocked…`
  classes, interfaces and types (`ClockedRequest`, `ClockedSnapshot`,
  `ClockedOutcome`, `ClockedMachine`, `ClockedError` among them),
  `loadClocked`, `clockedMachine`, and the `Run…` family. Which of them a
  host's page can reach was not sorted from which are internal.

## The order of the work

Each line is cut as its own OpenSpec change when it is taken up; none is
proposed by this note.

1. **The definitions, in the manual.** `concepts/execution-models.rst`
   states the three names and their definitions once, and every other page
   links to it. Under `skills/write-the-manual/SKILL.md`.
2. **Every sentence a reader is sent to.** The manual's concept, tutorial,
   how-to and reference prose; the READMEs; the unreleased entries of
   `HISTORY.rst` and of the packages' changelogs; the studio's
   `shop-skills/machinome-api/SKILL.md` and `shop-skills/machinome/SKILL.md`,
   which the floor's agents read as the contract. Words only: no name a
   program reads changes, so no project and no published page is touched.
3. **The manual's page names.** The six pages and the tutorial's four
   files above take the new names, with the old addresses redirected
   wherever the manual is hosted.
4. **The names a program reads**, in the order the open decisions below
   settle them: the Python names, then the document and the viewer's
   exported names together, since a document key and its reader move in one
   step.
5. **The framework's and the viewer's own identifiers, tests and
   fixtures.** Mechanical once the public names stand; no behaviour moves.
6. **The baseline specs**, changed by the changes above as each surface
   moves, never edited apart from one.
7. **The projects.** Each project's file names, model keys and prose are
   its own, changed in its own repository after the framework's names
   stand. The workspace's contract, `CLAUDE.md` and its skills, and the
   machinome.org pages follow in their own repositories.

Steps 1 to 3 are complete by themselves: after them a reader meets only
the three names, and nothing a project wrote stops working.

## Open decisions

In the order one depends on the other.

1. **The definitions above**, as the manual's wording.
2. **Whether `Time.running()` keeps its spelling.** It names the time
   base, as `Time.elapsed()` and `Time(loop=)` do, and `State` selects
   event-driven without being named for it; a manual that says "a
   mechanistic machine declares `Time.running()`" is consistent with both.
   Renaming it changes 71 files in 15 projects. Recommended: keep it, and
   rename every name that names the kind.
3. **Whether a renamed Python name keeps its old spelling for a time.**
   `machinome.simulation.clocked` is imported by 9 files of one project and
   `sim.running` read by 14 files of three; `Time.elapsed()`,
   `ClockedError` and `sim.clocked` by none. Recommended: rename outright
   and change the four projects in the same campaign, the old spelling
   refused by a message that names the new one.
4. **Whether the document's `clocked` key is renamed.** A new key is a new
   document version, read beside versions 1 through 14, and every page
   already exported keeps the old key. An app reads the machine through
   `useMachine()` and never names the key. Recommended: decided last, and
   only together with the viewer's exported names.
5. **What `viewer.run()` and `viewer.machine()` are called.** Neither says
   "running" or "clocked", and neither says which kind it answers for.
   A rename raises the viewer API number and changes every page that holds
   a handle.
6. **Accepted ADRs and released changelog sections.** Six framework ADRs
   carry a retired word in their titles (126, 128, 129, 131, 133, 139) and
   202 lines of the ADRs say "clocked". Recommended: none is rewritten; one
   new ADR records the names and the mapping, the ADR index points to it,
   and a released changelog section keeps the words it was released with.
   Archived OpenSpec changes and `workflow/archive/` are history and are
   not touched.

## What this note does not claim

- That any name has changed. The framework, its manual and its documents
  say untimed, running and clocked today.
- That the definitions are final wording.
- That a public name, a document key or a viewer handle will be renamed:
  those are the open decisions.
- That the counts hold after `11aaaaf5`, or that the pattern for "running"
  finds every use of the retired sense.
