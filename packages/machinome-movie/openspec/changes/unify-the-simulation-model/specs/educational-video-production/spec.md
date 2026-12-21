## MODIFIED Requirements

### Requirement: Presentation follows the authored model state

The film SHALL present the exported model's simulation at the authored
times, viewpoints and visibility states, independently of capture speed.
The tool MUST NOT create replacement mechanical behavior or imply support
for stateful replay.

#### Scenario: Explain a stroke slowly

- **WHEN** a shot maps its video interval to a shorter model interval or explicit model-time keys
- **THEN** frames follow that mapping without advancing by wall-clock time.

#### Scenario: Restore the whole assembly

- **WHEN** a reveal shot is followed by a shot with no hidden layers
- **THEN** the previously hidden parts are visible again.

#### Scenario: Revisit a pose

- **WHEN** the tested renderer returns to an identical time and presentation after another shot
- **THEN** it restores identical pixels in that same rendering environment.
