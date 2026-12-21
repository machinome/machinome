## MODIFIED Requirements

### Requirement: Directive arguments and validation

The directive SHALL take a required export-directory argument and options
`:height:` (default `480px`, bare numbers get `px`) and `:t:` (an instant in
elapsed seconds, a float validated to be finite and not below zero). The
former option `:autoplay:` SHALL fail the build with a message saying that a
machine runs from the moment it is loaded and naming `:t:` for an instant. It
SHALL fail the build with an actionable message when the argument is not a
directory (this error includes the exact `machinome export <node.py> -o <dir>`
invocation to run), has no `manifest.json`, or the manifest's `format` is not
`machinome-export` (these two name the offending path and expected format). It
SHALL also detect two different exports colliding on one output name, and
register the manifest as a dependency so docs rebuild when the export changes.

It SHALL additionally WARN, without failing the build, when the embedded
manifest declares a document version the installed viewer does not report as
one it renders — naming the export, the version the manifest declares and the
versions the viewer renders. The export being embedded is a committed
artifact the documentation build does not produce and cannot change, and the
embedded widget refuses such a document in the page, visibly; the warning is
what tells the author why, at build time, without failing a docs build over
an artifact it does not own. The check SHALL read the version off the
manifest the directive already opens and SHALL NOT load the CAD runtime.

#### Scenario: Missing export

- **WHEN** the directive's argument is not a directory
- **THEN** the build fails telling the user which `machinome export` command to
  run
- **WHEN** the directory exists but has no `manifest.json` or a foreign
  manifest format
- **THEN** the build fails naming the path and the expected
  `machinome-export` format

#### Scenario: The former autoplay option

- **WHEN** a doc gives the directive `:autoplay: no`
- **THEN** the build fails saying a machine runs from the moment it is loaded
  and naming `:t:`

#### Scenario: An instant before rest

- **WHEN** a doc gives the directive `:t: -1`
- **THEN** the build fails naming the option and the value

#### Scenario: An embedded export the viewer cannot render

- **WHEN** a doc embeds a committed export whose manifest declares version 16
  and the installed viewer reports that it renders version 17
- **THEN** the build completes and warns naming the export, the declared
  version and the versions the viewer renders

#### Scenario: An embedded export the viewer can render

- **WHEN** a doc embeds an export whose version the installed viewer reports
  it renders
- **THEN** the build completes with no such warning

### Requirement: Iframe rendering

For HTML builders the directive SHALL emit a lazy-loading `<iframe>`
(width 100%, configured height, no border) pointing at
`_machinome/<dest>/index.html`, mapping `:t:` to `?t=…`, so the embedded
machine is run from rest to that instant before it is first drawn. The iframe
SHALL carry `allowfullscreen`, so the embedded viewer may go full screen when
the reader asks. Non-HTML builders SHALL skip the node.

#### Scenario: An instant in docs

- **WHEN** a doc uses `:t: 3`
- **THEN** the built page embeds the widget at `?t=3`, the machine run from
  rest to three elapsed seconds before it is first drawn

#### Scenario: A reader watches an embedded model full screen

- **WHEN** a doc embeds an export with `.. machinome::`
- **THEN** the emitted iframe carries `allowfullscreen`
