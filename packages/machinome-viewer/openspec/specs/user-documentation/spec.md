# user-documentation Specification

## Purpose

Provide makers and embedding hosts with a complete, accurate, reproducible
user manual for the Machinome browser viewer, the viewer's pages of the
Machinome manual, separate from its development workflow records.
## Requirements
### Requirement: Makers have a viewer manual

The manual SHALL explain that machinome-viewer is the browser viewer of the
Machinome repository, the package `machinome.viewer.web`, how to install and
open it, inspect an assembly, operate posed, running and clocked models, and
capture or share a model. Its pages are the viewer's pages of the Machinome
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

### Requirement: Hosts have a complete public interface reference

The manual SHALL document every public browser mount, its options and returned
handle members, including navigation, drivers, instructions, running and clocked
execution, update and disposal behavior. It SHALL explain units, errors,
compatibility, and all supported command-line operations. Runnable embedding
examples SHALL use the package's own bundle and documents.

#### Scenario: A developer embeds the viewer
- **WHEN** a developer follows the embedding example and looks up a handle member
- **THEN** the example renders a model and the reference states how to call the
  member, its result, and relevant restrictions

### Requirement: The manual is reproducible and reviewable

The viewer's pages SHALL be built with the Machinome manual, from
`packages/machinome/docs/` with its Read the Docs theme and configuration,
with navigation, search, mobile-readable pages and a working interactive
example, the embedding guide's host page copied beside it by the build with
the installed viewer's bundle and a committed export. The build SHALL need
only the manual's `docs/requirements.txt`, no CAD backend and no Node tool,
and SHALL report broken documentation as build failures;
`scripts/check-docs-browser.py` SHALL review the viewer's built pages and
run their examples in Chromium. The framework's source distribution SHALL
carry the pages.

#### Scenario: The documentation is built from a clean checkout
- **WHEN** the documented build prerequisites and commands are followed
- **THEN** a warning-free HTML manual is produced, including its local interactive
  assets, and can be served for review

#### Scenario: A reader uses a narrow screen
- **WHEN** the manual is opened on a mobile-width viewport
- **THEN** its navigation, text and reference content remain usable without
  page-wide horizontal overflow

### Requirement: The manual states profile contact as part of the release

The viewer's owning compatibility and running reference surfaces SHALL describe the pointwise convex-profile predicate of document version 13 as a numeric value inside an ordinary running Bound, not as continuous collision certification or a new host operation. The 0.7.0 record SHALL state the release's viewer API and document versions 1–13 once, from the package's declarations, and SHALL name API 26 as the API at which version-13 profile contact arrived. Reader-facing pages SHALL not name the originating project or workspace paths, and SHALL not assert a push or upload not established by repository evidence. The reference SHALL state that a producer-supplied finite profile table is required, that the predicate treats touching as contact, and that malformed or numerically unrepresentable placements refuse rather than imply clearance.

#### Scenario: A reader checks the release's profile-contact capability
- **WHEN** a reader checks the compatibility and running-reference pages
- **THEN** the pages explain the version-13 pointwise predicate and its numeric-Bound scope, and the 0.7.0 record's API and document versions match `describe`

#### Scenario: A reader asks whether one evaluation proves a full motion safe
- **WHEN** a reader reads the running reference's profile-contact description
- **THEN** it does not claim continuous swept contact, installed-print completeness, collision volume, or a clearance epsilon

### Requirement: The manual states selected-joint handles as part of the 0.7.0 release

The viewer's owning compatibility and host-reference surfaces SHALL identify
API 27, the 0.7.0 release, as the API that presents separately named Turn
handles on one part when the selected joints differ, with document versions
1–13 unchanged. The changelog SHALL record the capability in the 0.7.0
section, and examples of `describe` SHALL match the package's declarations.
Reader-facing pages SHALL not name the originating project or imply a push or
upload.

#### Scenario: A host checks which viewer can operate a two-joint part

- **WHEN** a host reads compatibility or the controls reference
- **THEN** it learns that API 27 presents one named handle per selected
  joint on a shared part, API 26 refuses that valid table at load, and
  document version 13 alone does not imply the gesture capability

#### Scenario: A reader checks the release record

- **WHEN** a reader checks the 0.7.0 changelog section and the manual home
- **THEN** they see viewer API 27 and document versions 1–13, with no
  Unreleased section above the release

### Requirement: The manual states full-screen viewing

The maker's guide SHALL describe the full-screen control: where it
appears for a model with a timeline or a transport and for one without,
that `f` enters and leaves full screen, and that Escape leaves it. It
SHALL say that the control is absent where the browser or the embedding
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

### Requirement: The manual states film annotations as part of the 0.8.0 release

The host reference SHALL document `partOnScreen` and `project`, `highlight`
and `setView`'s up and field of view: how to call each, its result, its
units and coordinate frame, its errors and that reading renders nothing.
The compatibility page SHALL name API 28, part of the 0.8.0 release, as the
API that adds them, and the 0.8.0 changelog section SHALL record them under
API 28, without rewriting the recorded 0.7.1 facts: the 0.7.1 changelog
section SHALL keep stating API 27. The `describe` example SHALL match the
package's declarations. Reader-facing pages SHALL NOT name the originating
project, the film or the tool that asked for these members.

#### Scenario: A host looks up part tracking

- **WHEN** a host developer reads the viewer-handle reference
- **THEN** it finds `partOnScreen` and `project` with their pixel frame, the
  cases that answer nothing and the errors, and the API that introduced
  them

#### Scenario: A reader checks the release record

- **WHEN** a reader reads the 0.8.0 and 0.7.1 changelog sections and the
  manual home
- **THEN** the 0.8.0 section and the home state API 29 with these members
  arriving at API 28 in 0.8.0, and the 0.7.1 section still states API 27
  and claims none of them

### Requirement: The manual states the 0.8.0 release

machinome-viewer 0.8.0 SHALL be recorded as released with Machinome 0.8.0
on 5 October 2026 and numbered with it, declaring viewer API 29 and
document versions 1 through 13. The version SHALL live in
`pyproject.toml`, the package's `__version__`, the widget's `package.json`,
its member entry in the repository's npm lock and the built bundle's
banner; the API and the document versions SHALL live in the widget's
`package.json` alone. The reader-facing statements of the current release's
facts — the changelog's first release section, the section's index, the
compatibility page, the `describe` example and the manual's release facts —
SHALL agree with those declarations, each either
reading them through the manual's substitutions or compared with them by a
test. The 0.8.0 changelog section SHALL say what a host and a maker get in
it, name API 28 and API 29 where they arrived and say the document
versions do not move, and SHALL remain as released below the sections of
later releases. No Unreleased section SHALL stand above the latest
release's section, no reader-facing page SHALL describe the package as
unreleased, and no page SHALL call API 28 or API 29 unpublished. Every
reader-facing sentence about licensing SHALL state the licence of every
package of the Machinome repository, GPL-2.0-or-later or
CERN-OHL-S-2.0-or-later at the recipient's choice, a page through the
manual's `|framework_licence|`.

#### Scenario: A maker checks the release they installed

- **WHEN** a maker runs `machinome viewer describe`, reads the bundle banner
  and opens the viewer's reference section
- **THEN** each reports the latest release's version with viewer API 29
  and document versions 1 through 13, matching `pyproject.toml` and the
  widget's `package.json`, and the 0.8.0 changelog section still says it
  was released on 5 October 2026 together with Machinome 0.8.0

#### Scenario: A reader compares 0.8.0 with 0.7.1

- **WHEN** a reader reads the 0.8.0 changelog section
- **THEN** it says what a host and a maker gain over 0.7.1, which of it
  arrived at API 28 and which at API 29, that a bundle reporting API 27 has
  none of it, and that a 0.7 viewer reads a 0.8 export while this viewer
  reads every 0.7 export

#### Scenario: A reader looks for the licences

- **WHEN** a reader reads the licensing sentence of the README, the
  sharing guide or the changelog's current section
- **THEN** it states GPL-2.0-or-later or CERN-OHL-S-2.0-or-later, at the
  recipient's choice, as the licence of every package of the repository,
  naming no other licence

### Requirement: The manual states the 0.9.0 release

machinome-viewer 0.9.0 SHALL be stated as released with Machinome 0.9.0 on
31 October 2026 and numbered with it, declaring viewer API 29 and document
versions 1 through 13, unchanged from 0.8.1. The changelog's newest release
section SHALL be `0.9.0 — 31 October 2026` and say so; the compatibility page,
the `describe` example and the manual's release facts SHALL state 0.9.0,
released with Machinome 0.9.0.

#### Scenario: A maker checks the 0.9.0 release they installed

- **WHEN** a maker runs `machinome viewer describe`, reads the bundle banner
  and opens the compatibility page
- **THEN** each reports version 0.9.0 with viewer API 29 and document
  versions 1 through 13, and the changelog says it was released on
  31 October 2026 together with Machinome 0.9.0

#### Scenario: A reader compares 0.9.0 with 0.8.1

- **WHEN** a reader reads the 0.9.0 changelog section
- **THEN** it says the viewer is released with Machinome 0.9.0 and numbered
  with it, with API 29 and document versions 1 to 13 unchanged

### Requirement: The manual states a model's app

The viewer's pages of the manual SHALL state, as user guidance, that a model
may carry its own app which the viewer shows in place of its automatic panel;
which mounts show it and that suppressing the on-screen chrome suppresses it;
how the app places the picture; the helper `@machinome/viewer/app` and each of
its names, with what it returns and refuses; the handle's notification of a
clocked machine's changes and its answer whether a transition is drawn; what
a reader sees when an app cannot be shown and what each refusal of the
bundling means; that an app is bundled only from a source checkout with its
JavaScript dependencies installed in this release; and the viewer API that
carries the capability. A how-to SHALL walk a maker through giving a model
its app, from the declaration to the page, on the public contract alone.

#### Scenario: A maker looks up the helper

- **WHEN** a maker writing an app looks up `useMachine` in the viewer's
  reference
- **THEN** the reference states what it returns, when it re-renders, and
  that it refuses on a model that is not a clocked machine

#### Scenario: A host embedding the viewer reads about the app

- **WHEN** a developer embedding the viewer with the chrome suppressed reads
  the mount reference
- **THEN** it says the model's app is suppressed with the chrome

### Requirement: The manual states layers

The viewer's pages of the manual SHALL state, as user guidance, how a model's
app reads the layers a document declares and shows one: the handle's list of
layers, the lookup by key and its refusal, showing a layer and the whole
machine, and what `show` refuses; that a part the shown layer leaves out is
absent for drawing, pressing, hovering, its on-screen position and framing;
how the shown layer composes with focusing and hiding, what the navigation
state and the assembly snapshot report, and how the navigator marks the rows
the layer leaves out; what a republish does to the shown layer; that the
viewer presents no layer control of its own; what a document with malformed
layers is refused for; and the viewer API that carries the capability. The
shared how-to SHALL walk a maker from declaring the layers to the app's
buttons on the public contract alone.

#### Scenario: A maker writes the layer buttons

- **WHEN** a maker writing an app looks up `show` in the viewer's reference
- **THEN** the reference states what it takes, that `null` shows the whole
  machine, that a string is refused, and that the navigator's hidden parts
  stay hidden

#### Scenario: A maker reads the navigator under a layer

- **WHEN** a maker sees obscured rows while a layer is shown and looks them up
- **THEN** the layouts page says those rows are outside the shown layer and
  that their controls still report the maker's own setting

### Requirement: The manual states the app's hooks for every kind of model

The viewer's pages of the manual SHALL state, as user guidance, every name
the helper `@machinome/viewer/app` exports and, for each hook, what it
answers, when it re-renders the app and on which kind of model it refuses,
with the refusal's sentence: that the clocked machine's hook answers the
committed bank and whether a transition is being drawn, and not the layers;
that `useLayers()` answers the layers and the shown one on every model; that
`usePose()` answers a posed model's driver values and limits none to its
range; and that `usePlayer()` plays a posed model's instructions, stops one,
and lets a new play stop the one before. For `usePlayer()` it SHALL state
that a play's promise resolves to `'stopped'` when this player stopped it —
its stop, a later play, the component going away — and to `'ended'`
otherwise, a landing and a take-over from outside not told apart; that the
name it answers as playing is the instruction this call of the hook started
and that is still playing, `null` between two plays of a sequence, a play
started elsewhere not reported; and that the player belongs to the component
that called the hook, so an app calls it once and passes it down. The how-to
on a model's app SHALL say which hooks serve a posed, a clocked and a running
model, and the how-to on layers SHALL read and show them through
`useLayers()`.

#### Scenario: A maker writing an arm's app

- **WHEN** a maker writing the app of a posed model looks up the helper in the
  viewer's reference
- **THEN** the reference states `usePose()` and `usePlayer()`, what each
  answers, and that each refuses a model that is not posed, quoting the
  sentence

#### Scenario: A maker writing a sequence of moves

- **WHEN** a maker writing an app that plays moves in turn looks up
  `usePlayer()` in the viewer's reference
- **THEN** the reference says that an awaited play resolves to `'stopped'`
  when the player stopped it and to `'ended'` otherwise, and that what it
  answers as playing is `null` between two plays

#### Scenario: A maker writing layer buttons

- **WHEN** a maker follows the how-to on layers for a posed model
- **THEN** it reads the layers and the shown one with `useLayers()` and marks
  the shown button by comparing the layer with the one shown

### Requirement: The manual states the layer an export holds

The viewer's pages of the manual SHALL state, as user guidance, the handle's
`exported()` and the hook's `exported`: what each answers on a one-layer export
and on a whole one, that the answer is the very object the list of layers
holds, and when the hook re-renders for it; that a document naming a layer its
list does not hold is refused, with the refusal's sentence; that the paths a
page names in a one-layer export are those of its cut tree; what the panels of
a one-layer export present for a model without an app; what a viewer before
the capability does with the field; and the viewer API that carries it. The
how-to on layers SHALL show an app reading `exported` on the public contract
alone. The changelog's unreleased section SHALL name the viewer API it moves
to.

#### Scenario: A maker writes one app for every exhibit

- **WHEN** a maker writing an app shared by several one-layer exports of one
  model looks up `useLayers` in the viewer's reference
- **THEN** the reference states `exported`, that it is `null` on the whole
  model's export, and that it is the list's own object

#### Scenario: A maker meets the refusal

- **WHEN** a document is refused for naming a layer its list does not hold
- **THEN** the troubleshooting page names the refusal and says that
  `machinome export` never writes such a document, so it was written or edited
  by other means

