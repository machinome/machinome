## MODIFIED Requirements

### Requirement: A machine transport poses a bank on the viewer's machine

The take transport SHALL give, for a mounted viewer and the identity a take
was recorded on, a machine transport whose pose restores a whole bank, its
clock `time` included, on the viewer's machine with that identity and then
sets the camera it is given (with up and field of view from Viewer API 28)
or, given none, draws the viewer again with its own camera; and which
reports the bank the viewer's machine holds. Every pose SHALL have been
drawn when it returns, and no pose SHALL advance the viewer's time. It MUST
refuse, before anything is restored, set or drawn, a viewer that gives no
machine for the document, and a machine whose identity differs from the
take's, naming both identities and `take.identity`; the stage SHALL prefix
the refusal with the view and the shot.

#### Scenario: A pose with a camera
- **WHEN** a machine transport attached to the counter's viewer poses the
  bank with crank 1800, units 5 and `time` 4 and a camera, on a viewer of
  the Viewer API a film on a take requires
- **THEN** the machine is restored to a copy of that bank with the
  counter's identity, the camera with its up and field of view is set
  after it, no loop time is set, and the transport reports that bank.

#### Scenario: A pose without a camera
- **WHEN** the transport poses a bank and is given no camera
- **THEN** the machine is restored, and the viewer is drawn again with the
  camera, target, up and field of view it reports, so a viewer that draws
  only on request shows the bank.

#### Scenario: Another machine
- **WHEN** the viewer's machine has another identity than the take's
- **THEN** attaching is refused naming the viewer's identity, the take's
  and `take.identity`, and nothing is restored or drawn.

#### Scenario: No machine
- **WHEN** the viewer gives no machine
- **THEN** attaching is refused naming `viewer.machine()` and the Viewer
  API a film on a take requires, and nothing is restored or drawn.

### Requirement: A take transport seeks a take by the frame's own rule

Given a viewer and a take document, the object the pose rule reads,
`{model: {expectedDurationSeconds}, marks, take}` (a movie document whose
`model.timeMode` is `take`, or its resolution, is one), the take transport
SHALL give a transport whose `duration` is the take's length as the
document writes it, whose `marks` are the document's marks with their take
times in take-time order, and whose `seek(t)` poses, through the machine
transport, the bank the take gives at `t` clamped to the take, by the rule
the frame uses (`src/take.mjs`, imported and never copied), so a mark poses
exactly its recorded bank; `time()` SHALL report the last time sought, 0
before any. Attaching SHALL pose nothing. It MUST refuse, naming the field,
a document that carries no `take` block and a time that is not a number of
seconds.

#### Scenario: Every mark on the double
- **WHEN** the transport, bundled and loaded beside the viewer double whose
  machine answers the counter's take, seeks the fixture `count` to each of
  its marks `one` (2 s), `nine` (6 s) and `ten` (8 s)
- **THEN** the machine holds, after each seek, exactly the bank the take
  records at that mark, each pose being a restore and then a camera call,
  and no loop time is set.

#### Scenario: Every mark on the real viewer
- **WHEN** the viewer layer runs with a bundle of the Viewer API a film on
  a take requires, and the transport seeks the fixture counter's export to
  each mark of `count`
- **THEN** the bank the viewer's machine holds equals the recorded one at
  every mark.

#### Scenario: One time, another, and the first again
- **WHEN** the transport seeks a time inside a step, another time, and the
  first time again
- **THEN** the first and the third seeks hold the same bank and draw
  identical pixels, which differ from the second's.

#### Scenario: Outside the take
- **WHEN** the transport seeks -1 s or 9 s on the 8 s take
- **THEN** it poses the bank at 0 s or at 8 s and `time()` reports 0 or 8.

#### Scenario: A document without a take
- **WHEN** the transport is attached with a document that carries no
  `take` block
- **THEN** attaching is refused naming `take`, and nothing is posed.

### Requirement: A loop is the trivial take

Given a viewer of a `normalized-loop` document's export, the take transport
SHALL give a transport of `duration` 1, no marks and no machine, whose
`seek(t)` sets the viewer's normalized loop time to `t` clamped to
`[0, 1]`, drawn when it returns.

#### Scenario: A loop sought
- **WHEN** the viewer layer runs with a bundle and the transport seeks the
  seesaw's export to one time, another and the first again
- **THEN** the first and the third draw identical pixels, which differ
  from the second's, and a time past 1 sets the loop time to 1.

## RENAMED Requirements

- FROM: `### Requirement: A take transport seeks a clocked take by the frame's own rule`
- TO: `### Requirement: A take transport seeks a take by the frame's own rule`
- FROM: `### Requirement: A posed loop is the trivial take`
- TO: `### Requirement: A loop is the trivial take`
