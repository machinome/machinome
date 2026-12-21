## MODIFIED Requirements

### Requirement: Each viewer declares what it offers

The web viewer, `machinome.viewer.web` of the distribution `machinome-viewer`,
SHALL offer `present`, `capture`, `serve`, `embed` and `bundle`, read the
document versions its widget declares — for a widget of the document's one
form, the one version 17 — and honour, beyond the common snapshot options
(output, image size, time, camera), `--autocenter` and `--viewall`, which
describe what it does by default. The OpenSCAD viewer,
`machinome.viewer.openscad` of the distribution `machinome-viewer-openscad`,
SHALL offer `present` and `capture`, read no node-tree document, and honour
every snapshot option. Each provider SHALL import its machinery only when an
operation is called, so resolving it and asking its identity or the versions
it reads imports no web framework, browser driver or CAD library.

#### Scenario: The declarations

- **WHEN** both providers are resolved
- **THEN** the web viewer's `OPERATIONS` are `present`, `capture`, `serve`,
  `embed` and `bundle`, the OpenSCAD viewer's are `present` and `capture`,
  and each `CONTRACT` equals the seam's

#### Scenario: Asking whether a version is readable is cheap

- **WHEN** the builder asks the web viewer whether it reads document version
  17
- **THEN** the answer is given without importing the viewer's server, its
  capture, a web framework or a browser driver

#### Scenario: The OpenSCAD viewer does not bundle

- **WHEN** a build asks the `openscad` viewer to bundle a model's app
- **THEN** it is refused naming the build, bundling, the `openscad` viewer
  and `web` as the viewer that bundles
