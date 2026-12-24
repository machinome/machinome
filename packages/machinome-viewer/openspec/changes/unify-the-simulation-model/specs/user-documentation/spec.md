## ADDED Requirements

### Requirement: The manual states the app's hooks for every machine

The viewer's pages of the manual SHALL state, as user guidance, every name
the helper `@machinome/viewer/app` exports and, for each hook, what it
answers and when it re-renders the app, and that every hook works on every
machine and refuses none for what its tree declares: that `useViewer()`
answers the mount's handle; that `useMachine()` answers the machine's bank
as `bank`, re-renders after every change of the bank the page is told of,
not when only the clock moved, limits no value to its range, and answers
neither the layers nor whether a transition is drawn; that `usePlace(name)`
answers where the part a joint moves stands and re-renders each time the part
moves, a motor's part included, and never while it stands still; that
`useLayers()`
answers the layers and the shown one on every machine; and that
`usePlayer()` plays a declared instruction as a named signal, stops one,
and lets a new play stop the one before. For `usePlayer()` it SHALL state
that a play's promise resolves to `'stopped'` when this player stopped it —
its stop, a later play, the component going away — and to `'ended'`
otherwise, when every signal the play sent has ended, a landing, a halt and
a take-over from outside not told apart; that stopping ends the play's
signals where their inputs stand; that the name it answers as playing is the
instruction this call of the hook started and that is still playing, `null`
between two plays of a sequence, a play started elsewhere not reported; and
that the player belongs to the component that called the hook, so an app
calls it once and passes it down. It SHALL state that `usePose()` and
`usePlay()` are removed, that an app calling either is refused in its place
with the refusal's sentence, and what to write instead: `useMachine()` and
`usePlayer()`. The how-to on a model's app SHALL use the same hooks on every
machine and name no sort of machine, and the how-to on layers SHALL read and
show the layers through `useLayers()`.

#### Scenario: A maker writing an arm's app

- **WHEN** a maker writing the app of an arm looks up the helper in the
  viewer's reference
- **THEN** the reference states `useMachine()` and `usePlayer()`, what each
  answers, and that neither refuses a machine for what its tree declares

#### Scenario: A maker showing a motor's angle

- **WHEN** a maker who wants to show how far a motor's shaft has turned looks
  up the helper in the viewer's reference
- **THEN** the reference states `usePlace(name)`, the name to give it and
  that it follows the shaft while it turns

#### Scenario: A maker writing a sequence of moves

- **WHEN** a maker writing an app that plays moves in turn looks up
  `usePlayer()` in the viewer's reference
- **THEN** the reference says that an awaited play resolves to `'stopped'`
  when the player stopped it and to `'ended'` otherwise, and that what it
  answers as playing is `null` between two plays

#### Scenario: A maker porting an app

- **WHEN** a maker whose app calls `usePose()` reads the refusal and looks it
  up
- **THEN** the reference says `usePose()` is removed and to write
  `useMachine()`, reading the driver's value from its `bank`

#### Scenario: A maker writing layer buttons

- **WHEN** a maker follows the how-to on layers
- **THEN** it reads the layers and the shown one with `useLayers()` and marks
  the shown button by comparing the layer with the one shown

## MODIFIED Requirements

### Requirement: Makers have a viewer manual

The manual SHALL explain that machinome-viewer is the browser viewer of the
Machinome repository, the package `machinome.viewer.web`, how to install and
open it, inspect an assembly, operate a machine — which runs from the moment
it is loaded, is moved by signals sent from its panel, its parts and its
app, and whose time a maker or a page stops and runs again — and capture or
share a model. Its pages are the viewer's pages of the Machinome
manual, built with it: the how-to guides `howto/browser-viewer`,
`howto/share-an-export` and `howto/embed-the-viewer` and the reference section
`reference/viewer/` (change `join-viewer`). It SHALL state the released
version it documents, the framework's, install the package from the index
through the framework's `viewer` extra, keep the source build as the
contributor guide's path, and link to the framework's modeling documentation
inside the same manual. Its pages SHALL contain
user guidance, not development workflow records, decision records or the names
of the projects that motivated a behaviour. Until a release is uploaded, its
record describes the current source, stating the viewer API and document
versions once from the package's own declarations. A source correction landed
after a release is published SHALL appear in an Unreleased changelog section
that names the viewer API and does not retroactively attribute it to that
published release. A release that renumbers a published source without
changing it SHALL say so in its changelog section. An earlier release's
section SHALL remain as released below the sections of later releases.

#### Scenario: A maker arrives at the manual
- **WHEN** a maker opens the viewer's reference section or its operating
  guide
- **THEN** they can identify the viewer, find installation and operating
  instructions, and reach the framework's pages of the same manual without
  reading workflow records

#### Scenario: A maker reads which version they have
- **WHEN** a maker reads the section's index or the compatibility page
- **THEN** each states the viewer through the manual's release facts, the
  compatibility page stating the viewer's version, the set's, and the
  framework release it matches, and none describes the package as
  unreleased

#### Scenario: A reader checks a post-release source correction
- **WHEN** the changelog records a source correction after a version is
  uploaded
- **THEN** its Unreleased section states the applicable viewer API and keeps
  the historical release sections unchanged

#### Scenario: A reader checks an unpublished release record
- **WHEN** the changelog and manual describe a release that is at released
  state but not yet uploaded
- **THEN** they state the current source's viewer API and document versions,
  with no Unreleased section above the release

#### Scenario: A reader compares 0.7.1 with 0.7.0
- **WHEN** a reader reads the 0.7.1 changelog section
- **THEN** it says the viewer is the published 0.7.0 renumbered with
  Machinome 0.7.1, with API 27 and document versions 1 to 13 unchanged, and
  it remains as released below the sections of later releases

#### Scenario: A maker learns how a machine is operated
- **WHEN** a maker reads the operating guide
- **THEN** it says that every machine runs from the moment it is loaded,
  that the panel and the parts send signals, and that the speed is a
  positive timescale, and it names no sort of machine

### Requirement: Hosts have a complete public interface reference

The manual SHALL document every public browser mount, its options and returned
handle members, including navigation, drivers, instructions, the machine's
handle on every machine — `signal` and the list of `{input, status,
admitted}` its promise answers, `state`, `snapshot`, `restore`, `reset`,
`run()`, `stop()` and `run(seconds)` — the speed and its refusal of zero,
the notification of the machine's changes, update and disposal behavior. It
SHALL state every member and option the change to one machine model removed
and what its refusal says to write. It SHALL explain units, errors,
compatibility, and all supported command-line operations. Runnable embedding
examples SHALL use the package's own bundle and documents.

#### Scenario: A developer embeds the viewer
- **WHEN** a developer follows the embedding example and looks up a handle member
- **THEN** the example renders a model and the reference states how to call the
  member, its result, and relevant restrictions

#### Scenario: A developer looks up a removed member
- **WHEN** a developer whose page calls `setDriver` reads its refusal and
  looks it up
- **THEN** the reference says it is removed and to send a signal through
  `machine().signal`

### Requirement: The manual states full-screen viewing

The maker's guide SHALL describe the full-screen control: where it
appears, that `f` enters and leaves full screen, and that Escape leaves it.
It SHALL say that the control is absent where the browser or the embedding
page does not permit full screen. The embedding guide SHALL give its
iframe example the full-screen permission and state that without it the
control is hidden. The layout reference SHALL list the control's stable
class. The changelog SHALL record full-screen viewing in the section the
current source belongs to. While 0.7.0 is at released state and not
uploaded, that is the 0.7.0 section, with the viewer API and document
versions unchanged.

#### Scenario: A maker looks for full screen

- **WHEN** a maker reads the guide to using the viewer
- **THEN** they learn where the full-screen button is and that `f` and
  Escape enter and leave full screen

#### Scenario: A site embeds an export

- **WHEN** a developer copies the embedding guide's iframe example
- **THEN** it carries the full-screen permission, and the guide says the
  button is hidden without it

### Requirement: The manual states a model's app

The viewer's pages of the manual SHALL state, as user guidance, that a model
may carry its own app which the viewer shows in place of its automatic panel;
which mounts show it and that suppressing the on-screen chrome suppresses it;
how the app places the picture; the helper `@machinome/viewer/app` and each of
its names, with what it returns and, for the removed hooks, what their
refusal says to write; the handle's notification of the machine's changes;
what a reader sees when an app cannot be shown and what each refusal of the
bundling means; that an app is bundled only from a source checkout with its
JavaScript dependencies installed in this release; and the viewer API that
carries the capability. A how-to SHALL walk a maker through giving a model
its app, from the declaration to the page, on the public contract alone.

#### Scenario: A maker looks up the helper

- **WHEN** a maker writing an app looks up `useMachine` in the viewer's
  reference
- **THEN** the reference states what it returns, when it re-renders, and
  that it works on every machine

#### Scenario: A host embedding the viewer reads about the app

- **WHEN** a developer embedding the viewer with the chrome suppressed reads
  the mount reference
- **THEN** it says the model's app is suppressed with the chrome

## REMOVED Requirements

### Requirement: The manual states profile contact as part of the release

**Reason**: Profile contact is dropped; the reference no longer describes a
document carrying a profile table, and a document of that version is
refused by name. The 0.7.0 changelog section stays as released, as "Makers
have a viewer manual" requires of every earlier release's section.

**Migration**: Nothing replaces it. The framework's manual says what a model
writes instead of `ConvexProfile` and `profile_overlap`.

### Requirement: The manual states the app's hooks for every kind of model

**Reason**: There is one machine model; no hook serves or refuses a sort of
machine, and `usePose()` and `usePlay()` are removed.

**Migration**: "The manual states the app's hooks for every machine".
