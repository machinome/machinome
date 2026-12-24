## ADDED Requirements

### Requirement: The test command compares several pairs at once

`machinome test` SHALL accept `--jobs N`, `N` a whole number of 1 or more, and
under it SHALL have `assertNoSolidInterference` compare up to `N` pairs of
parts at the same time and name every pair that shares a place, as the
`test-framework` capability states. Another number SHALL be refused before
anything is built, naming the option. It SHALL be accepted on both engines and
with `--all`. Without it a run SHALL be the run it was: one pair at a time, no
process started, the same output. No environment variable SHALL set it.

#### Scenario: Four pairs at a time

- **WHEN** a user runs `machinome test lathe-1k62 --brep --jobs 4`
- **THEN** the pairs of the whole-assembly interference assertion are compared
  up to four at a time, and the run passes or fails as it would without the
  option

#### Scenario: No jobs

- **WHEN** a user runs `machinome test --jobs 0`
- **THEN** the command writes one error naming `--jobs` and exits nonzero,
  having built nothing
