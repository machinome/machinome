## ADDED Requirements

### Requirement: Folding a part from sheet stock is documented

The how-to on sheet parts SHALL teach folding a part from sheet stock with
`Build123dBentSheetNode`, beside cutting a flat one, and SHALL state, in this
order:

- the capability's standing: experimental; it needs build123d 0.14 on OCP
  8.0, which Machinome neither declares nor installs; no part has been
  produced from it; no cutting or bending software has read its flat file;
  the framework's continuous integration does not exercise it;
- what a reader on an environment without build123d's sheet-metal
  operations sees, both when their own module's import fails, quoting
  build123d's own message, and when the class statement is refused;
- how to write the part: both modes, `render()` returning the `BuildSheet`
  builder and returning the folded `Shell` with one declared
  `SheetMetalParameters` passed to every sheet-metal call; that the
  parameters are found by type under any name and at most one; that the
  bend radius is each fold's; each refusal; the flat file's layers, its
  notes and how their numbers are written; that a cutter cuts from `CUT`
  alone; and that the flat's path is the one `kept_artifacts()` returns,
  with the line a project writes to read it.

The examples of both modes SHALL be files of a project the framework's tests
build where build123d has its sheet-metal operations, included in the page
whole, each importing every name from its module and naming its values. The
API reference SHALL document `machinome.node.build123d.Build123dBentSheetNode`,
and the how-to on choosing a part backend SHALL list it with its module and
what it needs. No page SHALL say a bent sheet works with the dependencies
Machinome declares.

#### Scenario: A maker folds the hood

- **WHEN** a maker on an environment with build123d 0.14 on OCP 8.0 copies
  the how-to's Builder-mode example into a project and builds it
- **THEN** the build writes the hood's solid and its flat file, and the
  page has told them which layer to cut from and what the notes say

#### Scenario: A maker on the declared kernel

- **WHEN** a maker whose environment has the build123d Machinome declares
  copies the example and meets `ImportError: cannot import name 'BuildSheet'
  from 'build123d'`
- **THEN** the how-to has told them, before showing the example, that this
  is the declared build123d lacking the sheet-metal operations, which
  versions a bent sheet needs, and that Machinome does not install them

#### Scenario: The page's examples cannot drift

- **WHEN** an example of either mode on the page is edited
- **THEN** the edit is to a file the tests build, and the hood's
  measurements are checked against it where build123d has its sheet-metal
  operations
