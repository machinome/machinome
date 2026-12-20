## ADDED Requirements

### Requirement: An export may hold the parts of one layer

`export_node` SHALL take the key of one layer the exported model declares and,
given one, SHALL write an export holding only the parts on that layer. A part
is a node entry carrying a `model` or a `flexible` object; it is on the layer
when its own entry, or an entry above it in the tree the whole export would
publish, names the layer's key. Every part on the layer SHALL be kept and no
other part. The whole model SHALL still be built and serialized; a part that is
not kept SHALL NOT be registered in the piece inventory, its artifact SHALL NOT
be copied, and no marking artifact of it SHALL be copied. The `pieces` list
SHALL name only kept parts, in the order a whole export lists them, each
`count` counting the kept instances, and `models/` SHALL hold exactly the files
the document names. Nothing SHALL be written to the output directory when the
export is refused.

The key SHALL be checked against the layers the whole published tree declares.
A model that declares no layer SHALL be refused, naming the model's root class
and the key. A key the model does not declare SHALL be refused, naming the
root class and the key and listing every key the model declares, in the order
its whole document lists them. A layer that holds no part SHALL be refused,
naming the key, its label and the root class. Two different `Layer` objects of
one key in the whole published tree SHALL be refused as the whole export
refuses them, whether or not either is on a kept part. A widget-less export of
the parts of one layer SHALL be allowed, and a widget-less export of a root
that declares an app SHALL still be refused by the existing rule.

#### Scenario: The brake parts of a car

- **WHEN** a car whose brake assemblies declare the layer `brakes` is exported
  with that key
- **THEN** the document's parts are exactly the parts on `brakes`, `models/`
  holds only their files, and `pieces` lists only their pieces

#### Scenario: A part off the layer is never registered

- **WHEN** a part that is not on the layer carries a marking
- **THEN** neither its model nor its marking's artifact is under `models/`,
  and no piece names it

#### Scenario: An undeclared key

- **WHEN** the car is exported with the key `brakez`
- **THEN** the export fails naming `brakez` and listing the keys the car
  declares, and no output directory exists

#### Scenario: A model with no layer

- **WHEN** a model that declares no layer is exported with a key
- **THEN** the export fails saying the model declares no layer, and nothing is
  written

#### Scenario: A layer that holds no part

- **WHEN** the key names a layer declared on an assembly that publishes no
  part
- **THEN** the export fails naming the layer and its label, and nothing is
  written

#### Scenario: Without the widget

- **WHEN** a model without an app is exported with a key and without the
  widget
- **THEN** only `manifest.json` and `models/` are written, holding the
  layer's parts

### Requirement: A one-layer export cuts the tree

The tree of a one-layer export SHALL be the whole tree with every part not on
the layer removed, and then, in one walk from the leaves up that keeps every
child order:

- a group left with no child SHALL be removed;
- a group whose only remaining child is a group SHALL be joined to that child,
  repeatedly, into one entry, except that a group a kept entry of a running
  document's `controls` table names as its joint SHALL NOT be joined to the
  group below it;
- a group with exactly one child that is a part, or with two or more children,
  SHALL be left as it is;
- the root SHALL always be kept, SHALL join an only-child group by the same
  rule, and SHALL be named with the layer's label.

A joined entry made of an outer group and its only child group SHALL carry:
the two names joined by a space, U+00B7 and a space, outer first (except at the
root, which takes the label); the child's operations followed by the outer
group's, so the innermost node's operations come first and the outermost's
last, and every node below keeps the world transform it has in the whole
export at every value of the machine's inputs and states; the child's `color`
when it is not null and the outer group's otherwise; the larger of the two
`mtime`s; the child's `type`; the outer group's layer keys followed by the
child's keys the outer does not already name, the key absent when neither
names one; and the child's kept children. The root of a one-layer export SHALL
carry the operations of every group it absorbed, innermost first, followed by
its own.

#### Scenario: A chain of single groups becomes one entry

- **WHEN** a corner holds a tyre off the layer and an upright, the upright
  holds only a knuckle and the knuckle holds only a brake on the layer with
  two parts
- **THEN** the cut tree holds one entry named `left · upright · knuckle ·
  brake` with the brake's two parts, whose operations are the brake's, the
  knuckle's, the upright's and the corner's, in that order

#### Scenario: The root absorbs its only child

- **WHEN** the only child of the car's root left by the cut is its chassis
- **THEN** the cut root is named with the layer's label, carries the
  chassis's operations and holds the chassis's kept children

#### Scenario: A part keeps its place

- **WHEN** a part of the cut is posed at any value of the inputs
- **THEN** its world transform composed down the cut document equals the one
  composed down the whole export

#### Scenario: A joined entry keeps the nearest colour

- **WHEN** a knuckle declares a colour and the brake joined below it declares
  none
- **THEN** the joined entry carries the knuckle's colour

#### Scenario: A group with one part is left alone

- **WHEN** a pedal box on the layer holds one part
- **THEN** the cut tree keeps the pedal box with its part, unjoined

### Requirement: A one-layer export keeps the whole machine's behaviour

A one-layer export SHALL carry the whole model's `drivers`, `states`,
`instructions`, `program` and `clocked` objects, its `animation` and its `app`
record, as the whole export carries them, so the export behaves exactly as the
whole model; a driver, a state, an instruction or a commit that moves no kept
part SHALL stay. Its `bindings` SHALL be those of its own document. In a
running document's `controls` table, an entry whose part is not kept SHALL be
left out; every other entry SHALL name its part and its joint by their paths in
the cut tree and SHALL keep its `operation_span`, or its absence, its `axis`
and its `origin` as the whole export publishes them. The joint's own
operations SHALL lead the entry that holds them, at the indices they have in
the whole export, which the tree rule guarantees by never joining a kept
entry's joint to the group below it.

#### Scenario: The car still runs whole

- **WHEN** the car is exported with the key `brakes`
- **THEN** its `drivers`, `states`, `instructions`, `animation` and `app`
  equal the whole export's, and its `clocked` object equals the whole
  export's once each document's bindings are resolved

#### Scenario: A control on a dropped part

- **WHEN** a running model's button is declared on a part that is not on the
  layer
- **THEN** the one-layer document's `controls` has no entry for it, and its
  instruction is still in `instructions`

#### Scenario: A turn whose joint holds only a group

- **WHEN** the joint node of a kept turn holds, after the cut, only a group
- **THEN** the two are not joined, the entry names the joint by its own name
  in the cut tree, and its span, axis and origin are the whole export's

#### Scenario: A joint joined to the group above it

- **WHEN** the joint node of a kept control is the only child of a group that
  holds nothing else
- **THEN** the two are joined, the entry names the joined entry as its joint,
  and its span is the whole export's

### Requirement: A one-layer document names its layer

The `manifest.json` of a one-layer export SHALL carry a top-level `layer`, the
key the export was made for, written by the export alone and placed before
`root`. A whole export SHALL NOT carry the key, and SHALL be byte-identical to
the export the same model wrote before one-layer exports existed. The key SHALL
NOT change the document's version: the version SHALL be the one the cut
document's own content needs under the rules of the manifest contract, which
is lower than the whole export's when the cut leaves out the only content that
needed the higher one.

#### Scenario: The document says which layer it holds

- **WHEN** the car is exported with the key `brakes`
- **THEN** `manifest.json` carries `"layer": "brakes"`

#### Scenario: A whole export is unchanged

- **WHEN** a model declaring layers is exported without a key
- **THEN** its `manifest.json` carries no `layer` and is byte-identical to
  the one the same sources exported before this change

#### Scenario: The cut leaves out a colour choice

- **WHEN** the only colour choice of a clocked car is on a part off the
  exported layer
- **THEN** the whole export declares version 14 and the one-layer export
  declares 8
