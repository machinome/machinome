## Why

`assertNoSolidInterference` compares one pair of parts after another and stops
at the first that shares a place. The 1К62 lathe
(`projects/soviet-reconstruction`, `1k62-lathe-1970`) has 8,423 pairs whose
boxes meet, and one screw in its nut takes from eight to nearly forty minutes
on the B-rep engine: the first run takes hours, and a machine with several
overlaps shows them one run at a time. The lathe asks the pairs on several
processes in a script of its own, `checks/exact.py`, and the Pobeda car
(`projects/engines-reconstruction`) lists every overlap in one of its own; both
are written on the framework's private functions.

## What Changes

- `machinome test --jobs N` has `assertNoSolidInterference` compare up to `N`
  pairs at the same time, in processes of their own, and go through every pair,
  naming all that share a place and not only the first.
- Without the option nothing changes: one pair at a time, stopping at the
  first.
- The verdicts are the ones one process reaches, and are kept in the project's
  verdict store as before.

Presented to the pilot in prose and ratified on 24 December 2026.

## Capabilities

### Modified Capabilities

- `cli`: the option of `machinome test`.
- `test-framework`: how the assertion goes through its pairs under it.
- `user-documentation`: the option in the manual.

## Impact

`machinome/test.py`, a private module beside it for the processes,
`machinome/manager/test.py`; the manual's command reference and its page on
fast tests, the changelog, the Studio's `machinome-api` skill. No document,
no viewer and no other assertion changes.
