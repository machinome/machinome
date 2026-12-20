## ADDED Requirements

### Requirement: The manual states the layer an export holds

The viewer's pages of the manual SHALL state, as user guidance, the handle's
`exported()` and the hook's `exported`: what each answers on a one-layer export
and on a whole one, that the answer is the very object the list of layers
holds, and when the hook re-renders for it; that a document naming a layer its
list does not hold is refused, with the refusal's sentence; that the paths a
page names in a one-layer export are those of its cut tree; what the panels of
a one-layer export present for a model without an app; what a viewer before
the capability does with the field; and the viewer API that carries it. The
how-to on layers SHALL show an app reading `exported` on the public contract
alone. The changelog's unreleased section SHALL name the viewer API it moves
to.

#### Scenario: A maker writes one app for every exhibit

- **WHEN** a maker writing an app shared by several one-layer exports of one
  model looks up `useLayers` in the viewer's reference
- **THEN** the reference states `exported`, that it is `null` on the whole
  model's export, and that it is the list's own object

#### Scenario: A maker meets the refusal

- **WHEN** a document is refused for naming a layer its list does not hold
- **THEN** the troubleshooting page names the refusal and says that
  `machinome export` never writes such a document, so it was written or edited
  by other means
