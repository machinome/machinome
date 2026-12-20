## MODIFIED Requirements

### Requirement: An app reads and shows the layers on any model

The helper's hook `useLayers()` SHALL answer, on a posed, a running or a
clocked model alike, the layers the document declares, as the handle answers
them; the layer shown, as the very object of that list, or `null` while the
whole machine is shown; the layer the document holds, as the very object of
that list, or `null` for a document that holds the whole model; and the
handle's operation that shows one layer, or the whole machine for `null`, with
the handle's own refusals. It SHALL re-render the app when the list, the shown
layer or the layer the document holds changes, whoever changed it — the app,
the inspector, a script on the page, a republish — and SHALL answer the same
reading between two such changes, so a change of the focus or of the hidden
parts alone SHALL NOT give the app a new reading. A change made between the
app's first render and its subscription SHALL NOT be lost. It SHALL NOT refuse
any model; a model declaring no layer answers an empty list, no shown layer
and no layer held.

#### Scenario: The shown layer is one of the list

- **WHEN** a posed model's app renders a button per layer from the hook and a
  script on the page shows the layer `electrical`
- **THEN** the app re-renders, and the hook's shown layer is the same object
  as the list's `electrical` entry

#### Scenario: The navigator's work does not re-render the app

- **WHEN** a maker hides a part in the navigator while a layer is shown
- **THEN** the hook answers the same reading as before

#### Scenario: A republish relabels the shown layer

- **WHEN** the model is republished with the shown layer's label changed
- **THEN** the app re-renders with the new list, and the shown layer is the
  new list's entry for that key

#### Scenario: A running model's app

- **WHEN** the hook is used by the app of a running model
- **THEN** it answers the layers and the shown one, and the app is not
  refused

#### Scenario: An exhibit's app knows its exhibit

- **WHEN** the car's app reads the hook on the export of its layer `braking`
- **THEN** the layer the document holds is the list's `braking` entry, and on
  the car's whole export it is `null`
