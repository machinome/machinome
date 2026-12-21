## MODIFIED Requirements

### Requirement: Release-current narrative framing

The published user documentation's entry surface — the Sphinx index page,
the "why" page, the start pages, and the README's user-facing section — SHALL
present the framework as the released version defines it: a machine whose
declared inputs move its parts through joints and relations, every machine
simulated the same way — signals sent to its inputs and time run, with
memory where it declares it, exactly in Python and by hand in the viewer —
whose
parts span the full released leaf taxonomy (the modelling-backend adapters
plus sheet, imported-mesh, imported-STEP and flexible leaves). Entry pages
SHALL NOT present a superseded framing (such as backend aggregation, or a
machine simulated in one of several ways) as the product's thesis, and the
manual SHALL NOT teach a part moved by a formula of time: a part that keeps
moving is a motor on an input, stated with `rate=`.

#### Scenario: First contact with the landing page

- **WHEN** a reader opens the documentation index
- **THEN** its introduction names inputs, joints, relations, simulation,
  memory and the driveable viewer alongside modelling, and its navigation
  offers the tutorial, the how-to guides, the concept pages, the examples and
  the reference

#### Scenario: The "why" page matches the release

- **WHEN** a reader opens the "why machinome" page
- **THEN** every capability it claims exists in the released version, its
  backend list matches the released adapters, and no released leaf kind is
  absent from its story

### Requirement: The public motion surface is documented

The documentation SHALL document the released motion and simulation surface:
driver declaration and attribute reads, `set_state` with instance-qualified
ids, ports and `connect()`, joints and relations, instruction declarations,
controls on parts, the one simulation of every machine — signals and runs,
motors stated with `rate=`, `Play`, `State` with committing relations, stops
that halt signals, `sim.every` and `sim.at`, and test instants in elapsed
seconds — and scenario tests that run under both plain pytest and
`machinome test`. Every name exported by `machinome.simulation` SHALL appear in
at least one published page. Every page that embeds a model SHALL use a
committed export, so the documentation build runs no CAD stack.

The manual SHALL teach one model of simulation: one concept page SHALL state
how every machine is simulated, and no page SHALL present a machine as
simulated in one of several ways. The
upgrading page SHALL name every word of a model, a test or a page that the
one model removed, with what to write instead.

The joints page's passage on a joint declared where a parent declares a
child SHALL say that the joint's values are read where the child finally
rests, after every rest operation the parent applies to it, so that when
one of those operations is conditional a plain value is right for one
branch only and the argument to write is a callable of the realized
parent.

#### Scenario: Setting a driver from Python

- **WHEN** a reader looks up how to move a machine from code
- **THEN** the documentation shows `set_state` with a qualified dotted id,
  states that assignment to a driver attribute is rejected, and shows the
  driver being read back as an attribute

#### Scenario: Driving a published model in the browser

- **WHEN** a reader opens the tutorial chapter on instructions
- **THEN** an embedded committed export shows per-driver sliders and
  per-instruction buttons, and the page explains the layer-scoped controls
  and breadcrumb focus

#### Scenario: Testing a machine over time

- **WHEN** a reader needs to test a machine's behavior over time
- **THEN** the documentation shows a `ScenarioTest` building a `Sim` with no
  step, sending signals and running time, scheduling actions and assertions
  at instants with `sim.every` and `sim.at`, and running under pytest and
  `machinome test` unmodified

#### Scenario: Operating a machine with a stop, a control or memory

- **WHEN** a reader needs a machine that stops, is handled by its part, or
  remembers
- **THEN** the tutorial shows signals and runs, a ratchet stop that halts a
  signal and a control on the part, then `State` with a committing relation
  and a signal, and one concept page states how every machine is simulated,
  what it publishes and what it refuses

#### Scenario: A reader upgrades a model

- **WHEN** a reader's model, test or page uses a word the one model removed
- **THEN** the upgrading page names that word and what to write instead, as
  the refusal's own message does

#### Scenario: A site joint under a conditional rest placement

- **WHEN** a reader declares a joint where a parent declares a child, and
  the parent's rest placement of that child depends on a condition
- **THEN** the joints page's site passage tells them the values are read
  where the child finally rests, that a plain value is right for one
  branch only, and that a callable of the realized parent is what to write

### Requirement: Viewer and embedding claims are accurate

Embedding and viewer documentation SHALL state, through the shared
substitutions, the viewer API version the widget actually declares and the
document version it accepts, SHALL state what an export contains and the
one document version every machine publishes, SHALL show the
simplest host (an iframe of the exported page) and the Sphinx directive, and
SHALL link to the viewer's reference section of the manual for the complete
public mount-handle surface rather than restating it. It SHALL warn hosts that pin their own bundle when
older viewers cannot detect documents they do not understand. It SHALL
state that controls on parts work on every machine. Known interface
limitations SHALL be stated rather than left for the reader to discover.

#### Scenario: A host pins its own bundle copy

- **WHEN** an embedding host reads the embedding page
- **THEN** a prominent warning states that a pre-0.6 viewer silently
  renders only part of a newer document and that a pinned bundle must be
  upgraded with the framework

#### Scenario: A host builds its own control UI

- **WHEN** a host wants programmatic driving without the built-in chrome
- **THEN** the documentation points at the manual's guide to embedding the
  viewer and its browser API reference, and states that values there are in
  native driver units and that declared ranges never clamp

### Requirement: The examples page sends readers to machinome.org

The manual's examples section SHALL be one page that embeds no model, builds
no machine and pins no external repository. It SHALL send the reader to the
Foundry on machinome.org, where the simulated machines are shown live beside
their designs, and SHALL say what a reader finds there by what the machines
are and do, rather than by embedding or naming a project, sorting no machine
by how it is simulated. The manual SHALL carry no example page of
its own and no Git submodule; a page that mentions a full machine the
tutorial does not build SHALL point at the site, not at a page of this
manual.

#### Scenario: Reaching the examples

- **WHEN** a reader opens the examples page
- **THEN** it links to the Foundry on machinome.org, embeds no live model,
  and sorts no machine it describes by how it is simulated

#### Scenario: A page that used to point at an example

- **WHEN** a how-to or concept page refers to a full machine the tutorial
  does not build
- **THEN** it points at the Foundry on machinome.org and not at a page of
  this manual

#### Scenario: No example is pinned

- **WHEN** the repository is cloned
- **THEN** it has no `.gitmodules` and no `docs/example-*.rst` page

### Requirement: The declarative authoring surface is documented

The documentation SHALL cover the three layers of a value (parameter,
constant, port), the parameter kinds and the dimension algebra including the
`machinome.math` functions, derived formulas, class-body child declarations,
literal lists and `repeat`, a class-body list comprehension over module-level
values, an internal `render()` that positions and returns nothing, `omit()`,
root overrides from Python and from `--set` on the command line, a parameter
without a default, `check()` for guards over several parameters, the
lifecycle split — `render()` builds the machine at rest and places what
does not move, `simulate()` reads drivers, states and ports and moves what
does, motion composing innermost — the deprecation of driver reads in
`render()` with the warning a reader will see, and the two pitfalls:
class-level names are invisible to a class-body comprehension, and
structure that depends on a driver. It SHALL NOT recommend placement in
`__init__`. It SHALL state that a driver cannot be qualified on a repeated
or list-held child and that ports are the drive path for identical units.
The tutorial's dimensions chapter introduces parameters; the concept pages on
values and on rest and motion, and the how-to guide on repeating a unit and
varying a design, carry the rest.

Every example that declares a parameter SHALL import the kinds from the
dedicated build-parameter module, and every example that declares a port
SHALL import it from `machinome.motion.ports`. The concept
page on values SHALL state that build parameters come from that module while
node classes come from their own modules under the node package
(`machinome.node.assembly`, `machinome.node.cadquery`, ...), ports from the
motion package, and drivers from the simulation package. Every
tutorial chapter, how-to guide, concept page and the API reference SHALL read
drivers in `simulate()` and read no time, the node-tree, part and CLI pages SHALL
cross-reference the values page, and the changelog SHALL record the lifecycle
with the deprecation.

The API reference SHALL document the build-parameter module: the kinds, the
`Quantity` base a project subclasses, and the enumerator over a class's
declarations, in a section of its own beside the node, port, simulation and
testing sections. Its port section SHALL state `machinome.motion.ports`
as the import path for the port kinds.

#### Scenario: A reader learns where a kind comes from

- **WHEN** a reader looks up how to declare a parameter
- **THEN** the import line in the example names the build-parameter module,
  and the page says which module answers for parameters, for node classes
  and for drivers

#### Scenario: A reader looks up a kind in the reference

- **WHEN** a reader opens the API reference for `Length` or `Flag`
- **THEN** the reference documents it under the build-parameter module, with
  the module's import path stated in the section

#### Scenario: A reader replaces an `__init__`

- **WHEN** a reader who knows the constructor form looks up how to declare
  a leaf's parameters
- **THEN** the page shows the declared form beside the constructor form it
  replaces, states that identity is derived by the framework, and shows the
  value read back as a plain number in `render()`

#### Scenario: A reader repeats a unit

- **WHEN** a reader needs eight identical parts placed differently
- **THEN** the page shows `repeat` with per-unit placement in `render()`
  through `enumerate` and constants, states that the units share one
  artifact, and warns that a class-body list comprehension cannot see
  class-level names while one over a module-level table declares

#### Scenario: A reader guards two parameters against each other

- **WHEN** a reader has a rule that one declared dimension must exceed
  another
- **THEN** the page shows `check()` raising for the bad pair, states when
  the framework calls it and that a refused instance realizes no child,
  and that it is not called on a class that declares nothing

#### Scenario: A reader places a stationary part

- **WHEN** a reader asks where a once-only placement goes
- **THEN** the page shows it in `render()`, shows the moving part's
  operation in `simulate()`, states that the framework runs `render()`
  once and `simulate()` per instant, and that motion composes inside the
  rest placement

#### Scenario: A reader varies a design from the shell

- **WHEN** a reader wants to build the model at another size
- **THEN** the CLI page shows `--set name=value`, how a value is parsed by
  its kind, and what happens for a parameter with no default

#### Scenario: A reader migrates a render that reads a driver

- **WHEN** a reader's build prints the deprecation warning
- **THEN** the page shows the warning, the `render()` that caused it, and
  the same class with the read and its operations moved to `simulate()`

#### Scenario: A reader learns where a port comes from

- **WHEN** a reader looks up how to declare a port
- **THEN** the import line in the example names `machinome.motion.ports`,
  and the page says which module answers for parameters, for node classes,
  for ports, and for drivers

### Requirement: One tutorial machine carries the learning path

The manual's tutorial SHALL build one framework-owned machine, chapter by
chapter, in the order the framework describes a machine: a part; an input
moving a body through a joint and a relation; shared dimensions; one
coordinate driving another through a ratio and a law; instructions; fit
contracts proved red first; a scenario of signals and runs; a physical
stop that halts a signal and controls on a part; retained state and
committing relations; sharing the result. A driver and a joint SHALL appear
before any signal or run, and every chapter's machine SHALL be simulated the
one way every machine is. Every chapter's model SHALL be real source in
the repository that the framework suite imports, assembles and builds, and
every companion test a chapter writes SHALL run under `machinome test` in that
suite. Tutorial pages SHALL include their code from those modules and SHALL
embed only committed exports.

#### Scenario: A reader follows the tutorial in order

- **WHEN** a reader opens the tutorial's second chapter
- **THEN** the machine they build declares a `Driver` and a joint and relates
  them, and the viewer shows a slider that moves the part, before any signal
  or run has been introduced

#### Scenario: A chapter's code cannot drift from its page

- **WHEN** a chapter module is changed so that its model no longer builds or
  its companion test no longer passes
- **THEN** the framework suite fails naming the chapter

#### Scenario: A chapter shows a model

- **WHEN** a tutorial page embeds a live model
- **THEN** the export it names is committed under `docs/_exports/` and the
  documentation build needs no CAD stack to render it

### Requirement: The browser viewer is documented in the manual

The framework manual SHALL document the browser viewer, the package of the
distribution machinome-viewer installed by the `viewer` extra: three how-to
guides listed in the how-to part of the navigation, `howto/browser-viewer`
(inspect and operate a machine), `howto/share-an-export`
(publish an export, link a presentation, take a still) and
`howto/embed-the-viewer` (a working host page, its source included, and the
layouts); and a reference section, `reference/viewer/`, listed in the
reference part of the navigation, whose index names the distribution, its
install line, the viewer API through `|viewer_api|` and the document versions
through `|document_versions|`, followed by the mount, the viewer handle, the
layouts, the machine a page operates through `viewer.machine()`, the viewer
command `machinome viewer`,
compatibility and troubleshooting. Every public mount, option and handle
member of the widget SHALL have its entry in that section. The command line
reference SHALL hold a section `machinome viewer` stating its report, its
verbs `describe`, `serve` and `capture` and every option of the command,
linking the viewer command's page; no current page SHALL spell the former
command `machinome-viewer` with a verb. The framework's viewer, embedding,
sharing and installation pages and the sibling-manuals page SHALL link those
pages inside the manual, and no page SHALL link a separate viewer manual.

#### Scenario: A maker needs to operate the viewer
- **WHEN** a maker reads the framework's viewer page
- **THEN** they can follow a link inside the manual to the guide to operating
  a machine in the viewer

#### Scenario: A host needs a browser API detail
- **WHEN** a host reads the framework's embedding page
- **THEN** they can follow a link inside the manual to the viewer's complete
  API reference and the working embedding example

#### Scenario: The viewer's reference is complete

- **WHEN** the widget's tests run from the repository
- **THEN** each public member of the viewer's handles and options and each
  mount of `MachinomeViewer` has its entry in the pages under
  `reference/viewer/`, and the viewer's tests find the `describe` example's
  version, API and document versions equal to the package's

#### Scenario: No page sends a reader to the separate viewer manual

- **WHEN** the manual's pages and the framework's README are read
- **THEN** none links `machinome-viewer.readthedocs.io`, and the release
  facts' viewer API and document versions equal the widget's declaration

#### Scenario: The viewer command is in the command line reference

- **WHEN** the command line reference is read
- **THEN** its section `machinome viewer` names the report, the three verbs
  and every option the command's parser declares, and links the viewer
  command's page, and the framework's tests fail naming any option missing

#### Scenario: No page spells the former command

- **WHEN** the manual's current pages are read, the changelog and the
  upgrading page excepted
- **THEN** none spells `machinome-viewer describe`, `machinome-viewer serve`
  or `machinome-viewer capture`

### Requirement: Giving a model its own app is documented as a how-to

The manual SHALL carry a how-to that gives a model its own app, declaring
the extras it needs: declaring an `App`, imported from `machinome.app`, on the
root class, under any attribute name and at most one, and where its path is
relative to; where the app's files live and that a project carries only its
TypeScript, JavaScript and CSS files; what `machinome build`, `machinome
develop`, `machinome export` and the Studio do with the app; that only the
published root's declaration is read; each refusal and where it is shown;
that a widget-less export of a model with an app is refused; and that in this
release an app is bundled only from a source checkout of the repository with
its JavaScript dependencies installed; and that the hooks an app reads,
`useViewer`, `useLayers`, `useMachine` and `usePlayer`, work on every
machine. The API reference SHALL document `App`
beside `Layer`, and SHALL NOT list `app` among a node class's reserved
declarations; the command reference SHALL state what `export` and `build` do
with an app. The examples SHALL use the public contract alone and import every
name from its module.

#### Scenario: A maker gives a model its app

- **WHEN** a maker follows the how-to on a model
- **THEN** they declare the app, write it beside the model, and see it in
  `machinome develop`'s page in place of the panel, with no file of the
  framework's or the viewer's edited

#### Scenario: A maker meets a refusal

- **WHEN** a maker's app does not build and they look it up in the manual
- **THEN** the how-to says the model is still shown, where the sentence
  appears, and that the export refuses it

### Requirement: The conditional is documented with its limit

The API reference SHALL document `machinome.math.when(condition, something,
otherwise)` under the expression math, from its docstring: what counts as
true, the kinds it chooses between and what each refuses, that only the chosen
side counts wherever an expression is evaluated, that called with plain
numbers Python computes both arguments first, and that it chooses between
values and never which parts exist or what shape they have. The reference
SHALL say how it is published and that a document publishing one needs format
17 and the viewer API that reads it, through the configuration's
substitutions. The state-selected colour section SHALL teach `when` and name
`color_when` as deprecated in favour of it. The changelog's `Unreleased`
section and the status page SHALL record the new function and the deprecation. The
Studio-owned API contract skill SHALL teach the same spelling, kinds and
limits, and SHALL name `color_when` only as deprecated.

#### Scenario: A maker finds how to choose by state

- **WHEN** a maker looks up how to choose a value or a colour from a driver or
  an observation
- **THEN** the reference shows `when` imported from `machinome.math` with a
  bound and a colour example, and `color_when` appears only as deprecated

#### Scenario: The contract skill follows the framework

- **WHEN** the Studio's contract test reads the API skill
- **THEN** it finds `from machinome.math import when`, its signature, the
  format 17 requirement and `color_when` named as deprecated

## REMOVED Requirements

### Requirement: Profile contact is documented as a current-source, pointwise capability

**Reason**: Profile contact is dropped from the framework (the pilot, 20 December 2026): `ConvexProfile` and `profile_overlap` are no longer public names whose docstrings the manual tests.

**Migration**: Nothing replaces it. The changelog's 0.7.0 record stays as released history; the upgrading page names both words among those the one model removed, with what to write instead, under "The public motion surface is documented".
