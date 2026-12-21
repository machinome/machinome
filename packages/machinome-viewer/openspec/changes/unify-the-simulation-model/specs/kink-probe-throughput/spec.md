## REMOVED Requirements

### Requirement: Deterministic kink probes preserve the running outcome

**Reason**: The kink-cut search it sped up belonged to the viewer's second runtime, the one that integrated motion, which the viewer no longer has.

**Migration**: Nothing replaces it. A piecewise-affine level is cut at its
own kinks on the pieces of a run's path by the one runtime, pinned by the
one conformance corpus.
