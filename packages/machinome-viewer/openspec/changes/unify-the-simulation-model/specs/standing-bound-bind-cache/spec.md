## REMOVED Requirements

### Requirement: A repeated constraint bound may reuse exact standing values

**Reason**: The constraint search whose standing values it kept belonged to
the viewer's second runtime, the one that integrated motion, which the viewer no longer
has.

**Migration**: Nothing replaces it. The one runtime reads every bound's
threshold and its own coordinate once at the start of a run, and its
counters pin that cost.
