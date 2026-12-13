<!--
  machinome-viewer - the browser viewer for machinome models
  Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
  SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
-->

# A posed model's app, as a fixture

The sources of a model's own app for a posed model, and nothing else. The
model is `tests/fixtures/marked/`, the framework's marked bench, a posed
version 2 build with one driver, `angle`, reused verbatim: a test copies that
build to a temporary directory, gives the copy's document an instruction
`Turn` (`angle` to 90) and two layers, `dial` and `plate`, one on each part,
bundles `app/index.tsx` into the copy with the web viewer's `bundle_app`, and
writes the record it returns into the copy's document as `app`.

- `app/index.tsx`: the app. A default-exported component placing the
  picture with `<Viewport/>` above a bar holding the angle `usePose()`
  answers, a button playing `Turn` through `usePlayer()`, disabled while
  it plays, and a button per layer from `useLayers()` and one for the
  whole machine, each marked `aria-pressed` when it is the one shown.
- `app/app.css`: the app's stylesheet, every selector under `.posed-app`.

The project carries no `package.json`: the viewer bundles an app with its
own toolchain and its own React.
