## MODIFIED Requirements

### Requirement: One named easing vocabulary

Every eased value of a movie SHALL be shaped by one of five named curves:
`linear`, `smooth`, `in`, `out` and `in-out`. `smooth` SHALL be the curve a
camera move takes when it names none. Every curve MUST start exactly at the
earlier key's value, arrive exactly at the later key's value, and never
reverse or pass beyond either. `in` starts from rest, `out` arrives at rest,
and `in-out` does both, lingering visibly longer at each end than `smooth`.
A movie that names any other curve MUST be refused before any frame is
rendered, naming the curve and the five accepted names; a document that
names one MUST be refused naming the chapter, the shot, the field and the
curve.

#### Scenario: A curve reaches its key exactly
- **WHEN** a segment of any of the five curves ends at a key
- **THEN** the frame at that key's time shows exactly that key's camera or model
  second, as it would without easing.

#### Scenario: A misspelled or invented curve
- **WHEN** a movie names the curve `bounce` for a move or a model key
- **THEN** it is refused, naming `bounce` and the five accepted names,
  before any frame is rendered.

### Requirement: A camera move eases as its key says

A view's `move` SHALL take an optional `ease`, naming the curve of the move.
Position, target, field of view and up direction SHALL all follow that
curve. A move without `ease` SHALL move with `smooth`.

#### Scenario: A move that settles on the linkage
- **WHEN** a view moves from the camera `mechanism` to `linkage` with
  `ease` `out`
- **THEN** the camera is already travelling in the first frames of the move
  and comes to rest on the linkage at the move's `until`, where it holds.

#### Scenario: A steady push-in
- **WHEN** a view pushes in over its whole shot with `ease` `linear`
- **THEN** the camera approaches at constant speed from the first frame to the
  last.

#### Scenario: A lens change follows the same curve
- **WHEN** a move that narrows the field of view carries `ease` `in`
- **THEN** the field of view changes along the same curve as the position, and
  the picture's projected size still matches the requested field of view at
  the move's start and end.

### Requirement: A mechanism can start gently or settle into a beat

A shot's model keys SHALL each take an optional `ease`, naming the curve of
the segment that ends at that key. A key without `ease` SHALL be linear.
Every key SHALL still be met exactly, so a mechanical beat aligned to a
spoken word by a key stays aligned. Model time MUST NOT decrease and MUST
NOT pass beyond either key of a segment, whatever the curve, and keys whose
model time runs back MUST be refused, naming the shot and the key.

#### Scenario: Resume motion gently
- **WHEN** a shot's model keys hold one take second until 3.733 s and then
  run to a later one at 14 s with `ease` `in`
- **THEN** the machine leaves the held pose from rest and gathers speed, instead
  of jumping to full speed in one frame.

#### Scenario: Settle into the pause
- **WHEN** a shot's model runs to a key at 6.899 s with `ease` `out`, as the
  voice says "pause", and then holds
- **THEN** the mechanism slows to rest exactly at that key's take second,
  instead of stopping dead at full speed.

#### Scenario: Beats keyed to words stay on their words
- **WHEN** a shot's model keys anchored at spoken words are given any of the
  five curves
- **THEN** at each key's time the model is at that key's second, and no frame
  between two keys shows an earlier model second than the frame before it.

### Requirement: Eased frames are reproducible

An eased frame MUST depend only on its video time and the resolved
document. Seeking away and back, or resuming an interrupted render, SHALL
yield identical pixels.

#### Scenario: Revisit an eased instant
- **WHEN** preview poses an instant inside an eased camera move and an eased
  model segment, poses another instant, and returns
- **THEN** the pixels match the first capture exactly.

## REMOVED Requirements

### Requirement: Format 0.4, and older episodes unchanged

**Reason**: It defined the YAML episode format `machinome-video-draft/0.4`,
refused `ease` in formats 0.2 and 0.3, closed the field lists of a YAML
shot, its `simulation`, its model keyframes and its camera keys, and
promised the frames of older episodes unchanged. The YAML form of a film is
removed (ruling 3 of 21 December 2026); a movie document's fields are
closed by its schema (`movie-document`, "The document is checked against
its schema first").

**Migration**: A YAML episode is rewritten as a Python movie; its camera
keys become a view's moves, its model keyframes a shot's model keys, each
with the `ease` it had.
