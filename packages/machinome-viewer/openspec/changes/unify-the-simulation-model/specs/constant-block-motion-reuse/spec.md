## REMOVED Requirements

### Requirement: Repeated certified constant blocks retain exact motion

**Reason**: A block of relations ordered and integrated piece by piece
belonged to the viewer's second runtime, the one that integrated motion,
which is removed. The viewer has one runtime, which evaluates every law at a
point along a run's path; it orders no block and integrates nothing, so
there is no repeated block work to reuse.

**Migration**: Nothing replaces it. A model that relied on a dependency
cycle broken by selection is refused by the framework and is restated with a
`State` and `commits`; the one runtime's cost is pinned by its own counters.

### Requirement: Reuse cannot hide an error or event

**Reason**: The reuse it guarded belonged to the runtime that integrated
motion, which is removed.

**Migration**: Nothing replaces it. Every event on a run's path is located
by the one runtime, which the one conformance corpus pins against the
framework's engine.

### Requirement: Reuse belongs to one running engine

**Reason**: The runtime it scoped the reuse to is removed.

**Migration**: Nothing replaces it.
