## REMOVED Requirements

### Requirement: A retained follower moves only when either authored envelope pushes it

**Reason**: `Follow` is dropped: the framework refuses `Follow(lower, upper)`
where it is written, and the one document form carries no follower.

**Migration**: A `State` written by committing relations and a `drives`
whose law reads it, as the Curta's ball does.

### Requirement: Incompatible envelopes stop the source before penetration

**Reason**: `Follow` is dropped.

**Migration**: A `Bound` in the model; a stop halts the signals its level
reads and never the clock.

### Requirement: Unsupported Follow paths are refused, never approximated

**Reason**: `Follow` is dropped; a document that carried one is of an older
version and is refused by name, saying to export again.

**Migration**: Nothing replaces it.
