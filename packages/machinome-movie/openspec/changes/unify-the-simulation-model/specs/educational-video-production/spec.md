## MODIFIED Requirements

### Requirement: Invalid production inputs are refused before capture

Production SHALL check the film's timing, its take against the export it
was recorded on and the pinned source revision, named camera/layer
references and evidence file existence before rendering.

#### Scenario: Detect a stale export

- **WHEN** the machine identity the export publishes, or its recorded model revision, differs from what the film records
- **THEN** production fails before rendering frames from that export.

#### Scenario: Detect incomplete direction

- **WHEN** shots overlap or leave a gap, or reference an unknown layer or camera
- **THEN** production identifies the invalid input rather than silently omitting it.

### Requirement: Presentation follows the authored model state

The film SHALL present the machine as its take records it, at the authored
times, viewpoints and visibility states, independently of capture speed.
The tool MUST NOT create replacement mechanical behavior or imply support
for stateful replay.

#### Scenario: Explain a stroke slowly

- **WHEN** a shot maps its video interval to a shorter interval of take time or explicit take-time keys
- **THEN** frames follow that mapping without advancing by wall-clock time.

#### Scenario: Restore the whole assembly

- **WHEN** a reveal shot is followed by a shot with no hidden layers
- **THEN** the previously hidden parts are visible again.

#### Scenario: Revisit a pose

- **WHEN** the tested renderer returns to an identical time and presentation after another shot
- **THEN** it restores identical pixels in that same rendering environment.
