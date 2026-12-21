## MODIFIED Requirements

### Requirement: A staged document is photographed with a transparent background

The system SHALL photograph, for `machinome viewer capture STAGING -o PNG`, where
`STAGING` is a directory holding a `viewer.json` document beside the model
files it names. It SHALL copy the installed bundle and write a mount page
beside the document, serve the directory over a loopback HTTP server, display
the page in headless Chromium and capture the viewer's canvas into `PNG` with
a real alpha channel: every pixel not covered by the model fully transparent
and the model pixels opaque. `--imgsize WxH` (default `1920x1080`) sets the
image size and `--time` the instant, in elapsed seconds (default `0.0`); a
negative or non-finite `--time` SHALL be refused before any browser starts.

The staged document SHALL be of the one document form, version 17. The
machine SHALL be photographed at the instant `--time` names: loaded at rest,
every declared driver and state at its default and its clock at zero, and
run from rest to that instant with the signals that are on by default and
nothing sent, every event on the way committed, before the picture is
taken. At `--time 0.0` it SHALL be photographed at rest, with no time passed
and no signal sent. The clock SHALL be read under its name, `time`, wherever
the document's formulas read it. A staged document of an older version
SHALL be refused by name, as the viewer's loader refuses it, saying to
export again, and SHALL produce no image.

A staged document whose parts carry markings SHALL be photographed WITH them:
the marking artifacts are staged beside the models the document names, and the
photograph shows each marking in its own colour on the part that carries it,
exactly as the viewer draws it on screen. A staging that names a marking
artifact it does not hold SHALL refuse to mount and report that failure, rather
than producing a picture with a marking silently absent.

#### Scenario: A host composites a model onto its own surface

- **WHEN** a framework renders a staged document with the capture
- **THEN** the PNG's background pixels are fully transparent and the model
  pixels are opaque, so a host may composite it over any surface without
  removing a background

#### Scenario: A staging without a document

- **WHEN** the capture is asked for a directory holding no `viewer.json`
- **THEN** it fails naming the missing document and starts no browser

#### Scenario: A machine is photographed at rest

- **WHEN** the capture is asked for a staged document with no `--time`
- **THEN** the picture shows every part where its drivers' and states'
  declared defaults put it, the clock at zero, and no signal was sent to
  produce it

#### Scenario: A motor is photographed at an instant

- **WHEN** the capture is asked for a staged document whose motor's driver is
  on by default, with `--time 2.5`
- **THEN** the picture shows the motor's part where two and a half seconds
  of its rate carry it from rest, with every event on the way committed

#### Scenario: A negative instant is refused

- **WHEN** the capture is asked for a staged document with `--time -1`
- **THEN** it fails naming the option, starts no browser, and writes no
  image

#### Scenario: An older document is refused

- **WHEN** the capture is asked for a staged document declaring a version
  before 17
- **THEN** it fails naming the version and saying to export again, and
  writes no image

#### Scenario: A marked model is photographed with its markings

- **WHEN** the capture is asked for a staged document whose part carries a
  marking, staged beside the part's own model
- **THEN** the photograph shows the marking's colour where the marking is and
  the part's where it is not, and the same staging with its markings removed
  produces the picture without it

### Requirement: A photograph carries no full-screen control

A capture SHALL NOT photograph the viewer's full-screen control, whatever
the staged document and whether or not the headless browser permits full
screen. The pixels the transparent background promises SHALL stay
transparent where the control would otherwise stand.

#### Scenario: A staged machine is photographed

- **WHEN** a staged document is captured
- **THEN** the capture's page shows no full-screen control and the
  photograph's bottom-right corner is transparent

### Requirement: Eligible stills are captured without a continuing viewer frame loop

For every valid staged document, the capture SHALL use the viewer's on-demand
rendering mode with no driver controls and no part controls. It SHALL bring
the machine to the requested instant by running the stopped on-demand
machine from rest for that many seconds through the machine's handle,
sending no signal, and SHALL photograph it without starting an
animation-frame render loop.

After mount and final viewport/layout settlement, the capture SHALL explicitly draw the viewer's current public view before announcing that the page is ready to photograph. That redraw SHALL preserve camera, target, up, field of view, bank and requested instant. The resulting PNG SHALL retain the existing model, markings, transparency and requested dimensions.

Mode selection SHALL NOT strip instruction data, alter model geometry, hide model parts, weaken document validation, or change the caller's supplied option object. Existing malformed-document and refused-instant refusals SHALL remain refusals.

#### Scenario: A machine is photographed at an explicit instant

- **WHEN** a valid staged document is captured at a requested instant
- **THEN** the capture runs the machine from rest to that instant and draws
  it without a continuing viewer render loop, producing the model content,
  markings, camera and alpha behavior required by the existing contract

#### Scenario: A document declaring instructions is photographed on demand

- **WHEN** a valid staged document declaring instructions is captured
- **THEN** the capture draws on demand, retains the instruction data, and
  sends no signal, the named ones included

#### Scenario: Layout settles after the initial mount

- **WHEN** an eligible capture's viewport settles after the viewer's initial draw
- **THEN** readiness follows an explicit draw of the current public view and the photograph contains the correctly framed model at the requested dimensions rather than a cleared or stale canvas

#### Scenario: Mode selection does not repair a malformed document

- **WHEN** a malformed staged document or a refused instant is supplied
- **THEN** capture preserves the existing refusal, sends no signal and lets
  no time pass, and does not change document data or caller options to
  obtain an image
