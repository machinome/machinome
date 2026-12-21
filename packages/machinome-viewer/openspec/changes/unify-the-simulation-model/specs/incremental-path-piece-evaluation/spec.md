## REMOVED Requirements

### Requirement: Rebinding a followed quantity does no unchanged work

**Reason**: The followed quantities and their path pieces belonged to the viewer's second runtime, the one that integrated motion, which the viewer no longer has.

**Migration**: Nothing replaces it. The one runtime examines only the
relations and bounds that read a name moving on a piece of a run's path,
and its counters pin that cost.
