## MODIFIED Requirements

### Requirement: A model's app shows a layer and the viewer adds no control

The helper SHALL answer the document's layers and the one shown through a
hook of their own on every model, posed, running or clocked, re-rendering the
app when either changes; the hook that answers a clocked machine's bank SHALL
NOT answer them. Any app SHALL also read them, and show one, through the
mount's handle. The viewer SHALL present no control of its own that shows or
switches a layer: not in its panels, the inspector, the navigator or the
export page. A model with no app SHALL get no layer control from this
capability.

#### Scenario: The Enigma's buttons

- **WHEN** the Enigma's app renders a button per layer from the hook and one
  for the whole machine
- **THEN** each button shows its layer, or the whole machine, with no other
  control of the viewer's appearing

#### Scenario: A model without an app

- **WHEN** a model declaring layers and no app is shown
- **THEN** the whole machine is drawn and no layer control is presented

#### Scenario: A posed arm's layer buttons

- **WHEN** the app of a posed model renders a button per layer from the hook
  and marks the one shown
- **THEN** the app is not refused, and the mark follows the layer shown,
  whoever showed it
