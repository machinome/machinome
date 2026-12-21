## MODIFIED Requirements

### Requirement: The development page renders through the viewer package

The development page SHALL be a static page this package carries and the
server answers `/` with. It SHALL check the viewer status route, load the
installed bundle from the bundle route, and mount the package's **inspector
layout** against the served snapshot, its machine running from the moment
it is loaded — with the sidebar OPEN: a maker developing a machine is there
to inspect its parts, and no embedding constrains the page. The page's
query-string option collapses it for a link that wants the model alone. It
SHALL NOT carry its own tree walk, operation composition, expression
evaluation, clock or machine runtime, and SHALL NOT require a UI framework, a
package manager or a build step of its own.

It SHALL refresh a changed model through the package's targeted document
update rather than rebuilding its tree, preserving the maker's viewpoint and
avoiding refetch of unchanged geometry. It SHALL name the tab after the
model. It SHALL show a build error, and the remedy for an absent bundle, in
an error surface of its own **over a viewer that stays mounted**, so a
failed save does not discard the camera or the machine, and SHALL clear that
surface when the error clears. An installation whose viewer bundle is not
built SHALL answer the page with the build remedy while keeping every other
route available.

A targeted document update SHALL keep the machine — its bank, its clock and
the signals on their way — only when the republished machine's identity is
unchanged. Otherwise it SHALL discard the machine and load the republished
one at rest, every input and state at its declared default and its clock at
zero, and SHALL say which of the two it did. A coordinate SHALL NOT be
carried across a republish because an identifier happened to match.

#### Scenario: A built project is opened in the development loop

- **WHEN** a maker opens a completed project
- **THEN** it is coloured, lit and framed, its machine runs from the moment
  it is loaded, and the assembly sidebar is open beside it with the model's
  tree

#### Scenario: An edit refreshes without a teardown

- **WHEN** a rebuild completes and the reload channel signals the browser
- **THEN** the page updates the model through the targeted document update,
  keeping its canvas, camera, and unchanged meshes, and without loading the
  page again

#### Scenario: An installation without a built bundle

- **WHEN** a browser requests the page of a server whose viewer bundle is
  not built
- **THEN** it receives the page, which reports the build remedy, and the
  build, bundle and error routes still answer

#### Scenario: A failed save does not discard the model

- **WHEN** a rebuild fails and the page shows the build error, and a later
  save fixes it
- **THEN** the error is shown over the model rather than instead of it, the
  camera is where the maker left it, and the next successful build refreshes
  in place

#### Scenario: A cosmetic edit leaves the machine where it was

- **WHEN** a maker edits a part's geometry or colour while a signal is
  carrying an input part way to its target, and the rebuild republishes a
  machine of the same identity
- **THEN** the model refreshes and the machine is exactly where it was: the
  same bank, the same clock, and the signal still on its way

#### Scenario: An edit to the mechanism restarts the machine

- **WHEN** a maker edits a relation, a joint or a driver declaration, so
  the republished machine's identity differs
- **THEN** the machine is discarded, the new one is loaded at rest with its
  clock at zero, and the page says the machine was reset rather than
  carrying coordinates across two different mechanisms
