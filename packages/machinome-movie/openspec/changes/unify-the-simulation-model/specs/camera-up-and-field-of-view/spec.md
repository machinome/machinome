## MODIFIED Requirements

### Requirement: A camera move can change field of view and up

A view's `move` SHALL be able to take it to a camera whose field of view or
up direction differ from those of the camera it starts at. The audience
SHALL see the field of view and the up direction change smoothly over the
move with the same easing as position and target, and hold after the move
ends.

#### Scenario: Narrow onto the pawls
- **WHEN** a view moves from the `pawls` camera to a camera at the same
  position with a narrower field of view
- **THEN** the pawls grow on screen smoothly over the move while the camera
  does not move, and the projected size matches the requested field of view.

#### Scenario: Level the view while travelling
- **WHEN** a view moves between cameras whose up directions differ but are
  not opposite
- **THEN** the horizon turns smoothly between them and the up direction is
  never degenerate.

### Requirement: Impossible or unsupported camera moves are refused

Production MUST refuse, naming the shot and the time, a frame on which a
view's up direction lies along its viewing direction. `preview` and `render`
MUST refuse a frame whose viewer does not report back the requested field of
view and up.

#### Scenario: Up along the view
- **WHEN** a view's move turns its up direction onto its viewing direction
  at some output frame
- **THEN** `check` refuses it, naming the shot and the time of that frame.

## REMOVED Requirements

### Requirement: Constant up and field of view render exactly as before

**Reason**: It promised that YAML episodes, in either of their formats,
whose cameras share one up and field of view render as they did before
field-of-view moves existed, on any Viewer API from 21. The YAML form of a
film is removed (ruling 3 of 21 December 2026), and every film needs the
Viewer API a film on a take requires (`react-stage`).

**Migration**: None for a movie, whose frames are a function of its
resolved document (`movie-document`). A YAML episode is rewritten as a
Python movie.
