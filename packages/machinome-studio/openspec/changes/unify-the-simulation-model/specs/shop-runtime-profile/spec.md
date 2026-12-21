## MODIFIED Requirements

### Requirement: Machining guidance requires proven transmission and measured contracts
The shared machining skill SHALL require a driving pair to be shown to drive
rather than inferred from a tooth-count ratio and non-interference: engagement
is a paired perturbation contract in which the driven member fouls its mate
just past the backlash in both directions and stays free within it, with the
backlash angle derived in the test from the drawing rather than from the node.
It SHALL require meshing geometry to be sampled over one tooth pitch rather
than over a whole cycle of the machine's motion, and SHALL require a contract
to assert measured geometry rather than an attribute the node code sets.

#### Scenario: A project contracts a gear pair
- **WHEN** a runtime agent writes the contracts for a pair that transmits motion
- **THEN** the skill requires the paired blocked-beyond and free-within engagement contracts and a phase relation taken from the drawing, not a ratio computed from tooth counts

#### Scenario: A contract is written against node metadata
- **WHEN** a runtime agent asserts an attribute the node code itself sets
- **THEN** the skill treats that as no contract at all, since it cannot fail for any reason a maker cares about
