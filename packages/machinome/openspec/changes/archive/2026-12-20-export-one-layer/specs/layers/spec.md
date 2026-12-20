## MODIFIED Requirements

### Requirement: Every producer publishes the same layers

The build's `viewer.json`, the export's `manifest.json` and the browser
viewer's capture staging SHALL carry the same `layers` list and the same node
keys for the same model. A model that declares no layer SHALL be published by
each of them byte-identical to the document it published before layers
existed. An export that holds the parts of one layer is not the same document:
its tree is cut, and its layers are those of the requirement "A one-layer
export carries the layers of the parts it keeps".

#### Scenario: The build and the export agree

- **WHEN** a model declaring layers is built and exported
- **THEN** `viewer.json` and `manifest.json` carry equal `layers` lists and
  equal `layers` on every node entry

#### Scenario: An untagged model is unchanged

- **WHEN** a model that declares no layer is built after this capability
- **THEN** its `viewer.json` is byte-identical to the one built before it

## ADDED Requirements

### Requirement: A one-layer export carries the layers of the parts it keeps

The top-level `layers` list of an export holding the parts of one layer SHALL
hold one `{"key", "label"}` for each distinct key an entry of its cut tree
names, with the label it was declared with, in the order a depth-first walk of
the cut tree in child order first meets it. A joined entry SHALL name the keys
both of its nodes declare, the outer node's first. The exported layer SHALL be
in the list. A layer no kept part is on SHALL NOT be in it. For every kept part
and every key of the list, the part SHALL be on that layer in the one-layer
document exactly when it is on it in the whole export.

#### Scenario: A layer of the kept parts stays

- **WHEN** the car's front axle is on the layer `wheels` and its brakes, inside
  it, are exported with the key `brakes`
- **THEN** the one-layer document lists `wheels` and `brakes`, and every brake
  part is on both

#### Scenario: A layer of the dropped parts goes

- **WHEN** the car's body panels are the only parts on the layer `trim`
- **THEN** the one-layer document for `brakes` does not list `trim`

#### Scenario: Joined nodes keep both their layers

- **WHEN** a corner declaring `corner` holds only an upright declaring
  `pivot`, and the cut joins them
- **THEN** the joined entry names `corner` and then `pivot`
