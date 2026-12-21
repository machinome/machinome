## MODIFIED Requirements

### Requirement: A view on a take is posed by restoring its bank

For a view element whose frame state carries `bank`, the stage SHALL mount
its viewer instance without a loop time, attach the take transport's
machine transport to it once, with the take's identity, and keep it with
the instance; and on every frame SHALL pose the view through that
transport, which restores the whole bank, its clock `time` included, on the
viewer's machine handle, `machine().restore({identity, bank})`, and then
sets the camera: one restore and one camera call per frame, as before. It
MUST NOT set a loop time for that view, and it MUST NOT advance the
viewer's time: the time the machine shows is the time of the bank the
frame restored, whatever wall time passed between frames. The view's report
SHALL carry the bank the machine holds after the pose.
`window.film.transport(key)` SHALL return the machine transport of the
instance the view element `key` holds, or `null` for a view on a loop. At
mount, the stage MUST refuse, naming the view and the shot: a viewer that
gives no machine handle for the document, and a machine whose identity
differs from the take's, naming both identities and `take.identity`. A
movie on a take SHALL need the Viewer API at which `viewer.machine()`
answers `signal`, `run(seconds)` and `stop()` on every machine, for the
reason `take`, and the stage's refusal of an older viewer SHALL name it.

#### Scenario: A pose by bank
- **WHEN** the stage draws a frame of the counter whose view carries a bank
  with crank 1800, units 5 and `time` 4
- **THEN** the viewer's machine is restored to that bank with the
  counter's identity, the camera is set after it, no loop time is set, and
  the view reports that bank.

#### Scenario: The same frame after wall time has passed
- **WHEN** the stage poses a frame of the counter, waits several animation
  frames, and reads the view's report again
- **THEN** the machine still holds the frame's bank, its `time` unchanged.

#### Scenario: The transport reported
- **WHEN** the stage has drawn frames of the counter at the take's start,
  inside a step and at the mark `one`
- **THEN** `window.film.transport` of the view reports, after each, the
  bank the frame carried and the take's identity, at `one` the recorded
  bank; and for a view of the fixture tour, which is on a loop, it is
  `null`.

#### Scenario: A viewer without a machine
- **WHEN** the viewer mounted for a view on a take gives no machine handle
- **THEN** the stage refuses at mount naming the view, the shot and the
  machine it lacks.

#### Scenario: Another machine
- **WHEN** the machine's identity differs from the take's
- **THEN** the stage refuses at mount naming the view, both identities and
  `take.identity`.

#### Scenario: The requirement named
- **WHEN** the movie films a take and also highlights a part
- **THEN** it needs the Viewer API a film on a take requires, and the
  refusal of a viewer declaring an older one names `take` among its
  reasons.
