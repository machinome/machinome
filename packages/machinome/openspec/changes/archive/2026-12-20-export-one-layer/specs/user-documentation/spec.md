## ADDED Requirements

### Requirement: Exporting one layer of a machine is documented

The command reference SHALL state `machinome export --layer KEY`: that the key
is a layer's key as declared; which parts are kept; that every driver, state,
instruction and event of the model stays; the three refusals; and that it may
be combined with `--no-widget`. The how-to on showing one layer of a machine
SHALL state, as user guidance, how an export of one layer is cut: which groups
go, which are joined and how a joined group is named, that the root is named by
the layer's label, that every part keeps its place, which layers the export
lists, that the document names the layer it holds, and that a path an app
passes to the viewer is a path of the cut tree. Its examples SHALL use the
public contract alone. The changelog SHALL record the option under its
unreleased section.

#### Scenario: A maker exports one exhibit

- **WHEN** a maker reads the export command's reference to export the brakes
  of a car
- **THEN** it says to pass the layer's key with `--layer`, what the export
  holds, and what each refusal means

#### Scenario: A maker reads a joined name

- **WHEN** a maker sees `Left · Upright · Knuckle` in the navigator of a
  one-layer export and looks it up
- **THEN** the how-to says that a group whose only child was a group is joined
  to it, the names joined in order
