## ADDED Requirements

### Requirement: Bending a part from tube is documented

A how-to page, "Bend a part from tube", listed among the how-to guides after
the guide on sheet parts and declaring the `build123d` extra, SHALL teach
bending a part from round tube with `Build123dBentTubeNode`, and SHALL
state:

- the capability's standing: experimental; no bender and no bending software
  has read its bend file; the bend file is nominal, with no springback;
- how to write the part: `render()` returning a `RoundTube` of the
  centreline, drawn as straight runs joined by tangent arcs, and the stock's
  outside diameter and wall; `adjust(self, tube)` receiving the bent stock
  and returning it trimmed and drilled as one solid; that a straight tube is
  the same node with a straight centreline;
- each refusal, and that what a fabricator decides (minimum straight
  lengths, thinning, tooling, springback) is not checked;
- the bend file: its lines, that it is read from the centreline and never
  from what `adjust()` returns, the cut length as the centreline's length,
  the rotation's convention with its sign, and how its numbers are written;
  and that its path is the one `kept_artifacts()` returns, with the line a
  project writes to read it;
- what is deliberately not covered: square and rectangular sections, a
  table of points, springback and elongation, a tube on another backend.

The page's examples SHALL be files of a project the framework's tests
build, included in the page whole, each importing every name from its
module and naming its values. The API reference SHALL document
`machinome.node.build123d.Build123dBentTubeNode` and
`machinome.node.build123d.RoundTube`, and the how-to on choosing a part
backend SHALL list the bent tube with its module and the `build123d` extra.

#### Scenario: A maker bends the stand hoop

- **WHEN** a maker with `machinome[build123d]` installed copies the how-to's
  hoop example into a project and builds it
- **THEN** the build writes the hoop's solid with its feet cut and its legs
  bored, and its bend file, and the page has told them what each line of
  the file says and that no bender has read it

#### Scenario: The page's examples cannot drift

- **WHEN** an example on the page is edited
- **THEN** the edit is to a file the tests build, and the hoop's
  measurements and its bend file are checked against it on the declared
  kernel
