<!--
  machinome-viewer - the browser viewer for machinome models
  Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
  SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
-->

# An app reading where a motor's part stands, as a fixture

The sources of a model's own app, and nothing else. The model is
`tests/fixtures/spinner/`, a motor turning three blades from the moment it is
loaded, reused verbatim: a test copies that build to a temporary directory,
gives the copy's document the `places` of its blades, bundles `app/index.tsx`
into the copy with the web viewer's `bundle_app`, and writes the record it
returns into the copy's document as `app`.

- `app/index.tsx`: the app. A default-exported component placing the picture
  with `<Viewport/>` above a bar holding where the blade `b0` stands, from
  `usePlace()`, and the switch, from `useMachine()`, each with how often it
  was rendered.
- `app/app.css`: the app's stylesheet, every selector under `.spinner-app`.
