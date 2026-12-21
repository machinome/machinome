## MODIFIED Requirements

### Requirement: Installed viewer support identifies film annotations

The package's single capability declaration SHALL report viewer API 28 once
the viewer tracks parts and world points on screen, highlights parts with
the others kept, dimmed or ghosted, and adopts an up direction and a field
of view per view change. None of these capabilities reads a new document
field, so none of them changes the document versions the viewer reads. The
built bundle, the provider's report, `machinome viewer describe` and every
mount handle SHALL report the same API, and the existing bundle-currency
checks SHALL remain effective. This declaration SHALL NOT imply a package
release or revise the recorded 0.7.1 release, which declares API 27.

#### Scenario: A film host checks before mounting

- **WHEN** a host reads the installed viewer's API before relying on part
  tracking, highlighting or per-view up and field of view
- **THEN** it receives 28 or a later API from the package, the bundle and
  the mount handle alike

#### Scenario: An older bundle is told apart

- **WHEN** a host finds API 27
- **THEN** it knows none of the three capabilities is present, without
  calling a member to find out

## REMOVED Requirements

### Requirement: A play-capable distribution advertises its capability

**Reason**: It declared an API and a list of document versions for the
runtime that integrated motion, which is removed with every document
version before the one form. Its numbers were already superseded.

**Migration**: The single declaration under "The viewer declares its API
version" and the report under "A framework finds the installed viewer at its
address" state the API and the one document version the bundle reads,
version 17; every older version is refused by name, saying to export again.

### Requirement: Installed viewer support includes retained time drives

**Reason**: Time drives are removed: the framework refuses a relation driven
by the clock, and a motor is `rate=` on a relation whose sources a signal
switches. The document versions it declared are refused by the one form.
The distribution's one version is stated by "The package is licensed and
versioned as one" and the release records of the manual.

**Migration**: A model writes `on = Driver(default=1)` and
`on.drives(part, rate=...)`; the declaration is "The viewer declares its API
version".

### Requirement: Installed viewer support identifies source-timed running

**Reason**: The source-timed execution it declared belonged to the runtime
that integrated motion, which is removed with its document versions.

**Migration**: "The viewer declares its API version".

### Requirement: Installed viewer support identifies two-envelope Follow

**Reason**: `Follow` is dropped, and its document version is refused by the
one form.

**Migration**: A `State` written by committing relations and a `drives`
whose law reads it; the declaration is "The viewer declares its API
version".
