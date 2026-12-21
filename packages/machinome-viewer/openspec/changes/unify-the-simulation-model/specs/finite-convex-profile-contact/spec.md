## REMOVED Requirements

### Requirement: A serialized finite convex profile is validated before running

**Reason**: Profile contact is dropped: the framework refuses
`ConvexProfile(...)` and `profile_overlap(...)` where they are written, and
the one document form carries no profile table.

**Migration**: A model states such contact as a rule of the machine's
position, as the Curta's lever does, or as a `Bound`; a document that
carried a profile table is of an older version and is refused by name,
saying to export again.

### Requirement: A pointwise rigid profile call returns inclusive contact

**Reason**: Profile contact is dropped; the one document form carries no
profile call.

**Migration**: A rule of the machine's position or a `Bound` in the model.

### Requirement: Profile contact composes with existing numeric running bounds

**Reason**: Profile contact is dropped, and so is the engine whose bounds
it composed with.

**Migration**: A `Bound` in the model, read by the one runtime as every
bound is.

### Requirement: Repeated profile work preserves observable evaluation

**Reason**: Profile contact is dropped; there is no profile work to repeat.

**Migration**: Nothing replaces it.
