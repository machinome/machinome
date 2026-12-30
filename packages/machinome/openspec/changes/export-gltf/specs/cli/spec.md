## MODIFIED Requirements

### Requirement: Export command

The system SHALL provide `machinome export [reference]` with `-o/--output` (default
`export`), `--fps` (default 30), `--frames` (default 360), `--viewer <name>`
(the viewer whose files the export embeds; default the project's declared
viewer, else `web`), `--no-widget`, `--layer <key>` (the key of one layer
the model declares, as written in `Layer(key, label=...)`; the export then
holds only the parts on that layer, under the export capability) and `--gltf`
(the export then also holds `model.glb`, under the export-gltf capability).
`--gltf` SHALL be accepted with every other option. With the
widget, the chosen viewer SHALL be asked through the seam for the files it
embeds, and a viewer that does not embed SHALL be refused by name;
`--no-widget` SHALL resolve no viewer. A node that fails to load reports to
stderr and exits 1. A key or a glTF recording the export refuses SHALL be reported to stderr as
the export's sentence, and the command SHALL exit 1 having written nothing.
Artifact contents are specified in the export capability.

#### Scenario: Default export

- **WHEN** a user runs `machinome export -o docs/_exports/windmill`
- **THEN** the output directory contains `manifest.json`, `models/`, and the
  embeddable widget files

#### Scenario: A viewer that does not embed

- **WHEN** a user runs `machinome export --viewer openscad`
- **THEN** the command fails naming the `openscad` viewer, embedding and
  `web`, and writes no output directory

#### Scenario: One layer of a model

- **WHEN** a user runs `machinome export pobeda_car --layer braking`
- **THEN** the output directory holds the export of the parts on the layer
  `braking`, with the widget and the model's app

#### Scenario: A key the model does not declare

- **WHEN** a user runs `machinome export --layer brakez` on a model that
  declares no such layer
- **THEN** the command writes `Error:` followed by the sentence naming
  `brakez` and the keys the model declares, exits 1, and writes no output
  directory

#### Scenario: A glTF recording

- **WHEN** a user runs `machinome export --gltf` on a timeline machine
- **THEN** the output directory also contains `model.glb`

#### Scenario: A machine glTF cannot hold

- **WHEN** a user runs `machinome export --gltf` on a running machine
- **THEN** the command writes `Error:` followed by the sentence that says why,
  exits 1, and writes no output directory
